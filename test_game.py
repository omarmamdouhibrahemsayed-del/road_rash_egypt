import os
import sys
import json
import pytest

# تشغيل Pygame في وضع بدون شاشة (Headless) للاختبارات
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

# استيراد الكود الأساسي (تأكد أن اسم الملف لديك cairo_road_rash.py أو عدل الاسم هنا)
import cairo_road_rash as game_mod


@pytest.fixture
def tmp_save(tmp_path, monkeypatch):
    """استخدام ملف حفظ مؤقت حتى لا يتم تعديل بياناتك الحقيقية أثناء الاختبار."""
    fake_file = tmp_path / "save_data.json"
    monkeypatch.setattr(game_mod, "SAVE_FILE", str(fake_file))
    return fake_file


@pytest.fixture
def game(tmp_save):
    """إنشاء نسخة من اللعبة مهيأة للاختبار."""
    g = game_mod.RoadRashGame()
    yield g
    pygame.quit()


# ==============================================================================
# 1. اختبارات الإعدادات ومحتوى القاهرة الجديد
# ==============================================================================
def test_cairo_shops_and_rivals_exist():
    assert len(game_mod.CAIRO_SHOPS) >= 10
    for shop in game_mod.CAIRO_SHOPS:
        assert "name" in shop and len(shop["name"]) > 0
        assert len(shop["bg"]) == 3
        assert len(shop["fg"]) == 3
    assert len(game_mod.RIVAL_NAMES) >= 8


def test_bikes_configuration():
    assert len(game_mod.BIKES) == 8
    prices = [b["price"] for b in game_mod.BIKES]
    assert prices[0] == 0
    assert prices == sorted(prices)


def test_themes_include_cairo_landmarks():
    for key in ("day", "sunset", "night"):
        theme = game_mod.THEMES[key]
        for color_key in ("pyramid_light", "pyramid_dark", "tower_c", "mosque_c"):
            assert color_key in theme
            assert len(theme[color_key]) == 3


# ==============================================================================
# 2. اختبارات نظام الحفظ والتحميل (JSON)
# ==============================================================================
def test_save_and_load_cycle(tmp_save):
    data = game_mod.load_save()
    assert data["unlocked_level"] == 1
    assert data["equipped_bike"] == 0

    data["cash"] = 9999
    data["owned_bikes"].append(1)
    game_mod.write_save(data)

    reloaded = game_mod.load_save()
    assert reloaded["cash"] == 9999
    assert 1 in reloaded["owned_bikes"]


def test_corrupted_save_falls_back_to_default(tmp_save):
    tmp_save.write_text("{invalid json", encoding="utf-8")
    data = game_mod.load_save()
    assert data == game_mod.default_save()


# ==============================================================================
# 3. اختبارات توليد المراحل والمسار
# ==============================================================================
@pytest.mark.parametrize("level", [1, 25, 50])
def test_generate_level_config(level):
    cfg = game_mod.generate_level_config(level)
    assert cfg["level"] == level
    assert cfg["segments"] > 900
    assert 6 <= cfg["num_rivals"] <= 12
    assert cfg["reward_1st"] > 0


def test_build_track_creates_cairo_buildings_with_shops(game):
    cfg = game_mod.generate_level_config(1)
    game._build_track(cfg)
    assert len(game.segments) > cfg["segments"]

    buildings = [
        prop
        for seg in game.segments
        for prop in seg["props"]
        if prop["type"] == "building"
    ]
    assert len(buildings) > 0
    shops_found = [b["shop"] for b in buildings if b.get("shop") is not None]
    assert len(shops_found) > 0


# ==============================================================================
# 4. اختبارات السباق، المتنافسين، والقتال (Kick & Knockdown)
# ==============================================================================
def test_start_race_spawns_named_rivals(game):
    game.start_race(1)
    assert game.state == "RACE"
    assert len(game.rivals) == game.level_cfg["num_rivals"]
    for r in game.rivals:
        assert isinstance(r["name"], str) and len(r["name"]) > 0
        assert r["hp"] == 100.0
        assert r["crashed"] is False


def test_trigger_kick_hits_nearby_rival(game):
    game.start_race(1)
    rival = game.rivals[0]
    # وضع المنافس على يمين اللاعب مباشرة داخل مدى الركل
    rival["z"] = game.player_z + 100
    rival["x"] = game.player_x + 0.30
    initial_hp = rival["hp"]

    game.trigger_kick(1)
    assert rival["hp"] < initial_hp
    assert game.kick_side == 1
    assert game.kick_cooldown > 0


def test_finish_race_awards_cash_and_unlocks_next_level(game):
    game.start_race(1)
    start_cash = game.save["cash"]
    game.player_rank = 1
    game.knockdowns = 2

    game._finish_race(knocked_out=False)
    assert game.state == "RESULTS"
    assert game.save["unlocked_level"] == 2
    assert game.save["cash"] > start_cash
    assert game.race_result["total_earned"] == (
        game.race_result["prize"] + game.race_result["ko_bonus"]
    )


def test_finish_race_wrecked_does_not_unlock_level(game):
    game.start_race(1)
    game.knockdowns = 1
    game._finish_race(knocked_out=True)

    assert game.state == "RESULTS"
    assert game.race_result["status"] == "WRECKED!"
    assert game.race_result["prize"] == 0
    assert game.save["unlocked_level"] == 1


# ==============================================================================
# 5. اختبارات الرسم (Smoke Tests بدون أخطاء)
# ==============================================================================
def test_render_race_and_menus_no_crash(game):
    game.render_menu()
    game.render_level_select()
    game.render_shop()
    game.start_race(1)
    game.render_race()
    game._finish_race(knocked_out=False)
    game.render_results()