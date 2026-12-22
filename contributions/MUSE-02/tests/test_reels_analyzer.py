import sys
sys.path.insert(0, "scripts")
from reels_analyzer import category, group_key

def test_category():
    assert category("reels-factory/simple/x-project/media/partial_movie_files/A/a.mp4") == "manim_partial_fragment"
    assert category("reels-factory/simple/coffee-bag-v1.mp4") == "simple_final_or_draft"
    assert category("reels-factory/archive/old.mp4") == "archive"
    assert category("reels-factory/qualification/rapier/v1.mp4") == "qualification_experiment"

def test_group_versions_together():
    assert group_key("simple/reel-wheel-v1.mp4") == group_key("simple/reel-wheel-v2.mp4")
    assert group_key("simple/coffee-bag-v1.mp4") != group_key("simple/pasta-stick-v1.mp4")

if __name__ == "__main__":
    test_category(); test_group_versions_together(); print("PASS")
