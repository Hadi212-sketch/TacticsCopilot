"""Pinned, source-audited match IDs usable for both sequences and key moments.

This is a demonstration catalogue, not a benchmark. IDs are included only when
the pinned source scan found at least one semantic candidate with all selected
T0/T1/T2 360 frames and at least one goal/card/penalty moment.
"""

REVISION = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"

WORLD_CUP_STAGES = {
    10: "Group Stage",
    33: "Round of 16",
    11: "Quarter-finals",
    15: "Semi-finals",
    25: "Third Place",
    26: "Final",
}
WORLD_CUP_STAGE_RANK = {stage_id: rank for rank, stage_id in enumerate(WORLD_CUP_STAGES)}

WORLD_CUP_KNOCKOUT_IDS = (
    3869117, 3869118, 3869151, 3869219, 3869220, 3869253, 3869254,
    3869321, 3869354, 3869420, 3869486, 3869552, 3869685,
)

# Group-stage candidates passed the same semantic selector with only its
# competition-stage scope wrapper used for the expanded demo catalogue.
WORLD_CUP_GROUP_IDS = (
    3857276, 3857271, 3857296, 3857274, 3857255, 3857278, 3857273, 3857275,
    3857261, 3857290, 3857298, 3857285, 3857297, 3857294, 3857266, 3857284,
    3857254, 3857301, 3857268, 3857269, 3857292, 3857256, 3857257, 3857258,
    3857288, 3857267, 3857287, 3857260, 3857264, 3857270, 3857263, 3857259,
    3857286, 3857299, 3857293, 3857281, 3857280, 3857279, 3857262,
)

MATCHES_WITH_COMPLETE_SEQUENCES = WORLD_CUP_KNOCKOUT_IDS + WORLD_CUP_GROUP_IDS

if len(WORLD_CUP_KNOCKOUT_IDS) != 13 or len(WORLD_CUP_GROUP_IDS) != 39:
    raise RuntimeError("World Cup demo catalogue integrity check failed")
if len(set(MATCHES_WITH_COMPLETE_SEQUENCES)) != 52:
    raise RuntimeError("World Cup demo catalogue contains duplicate match IDs")
