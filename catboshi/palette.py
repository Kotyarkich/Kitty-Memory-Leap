"""The 32-color Archive palette, shared by the new pixel-art surfaces."""
INK = (14, 16, 21)
COAL = (27, 30, 36)
SLATE = (53, 58, 67)
STEEL = (100, 112, 118)
PAPER = (238, 224, 187)
CREAM = (199, 181, 145)
OCHRE = (137, 107, 76)
AMBER = (251, 189, 88)
OXIDE = (45, 30, 24)
RUST = (106, 48, 33)
COPPER = (174, 77, 44)
EMBER = (238, 120, 63)
ROOT = (21, 35, 31)
MOSS = (44, 73, 57)
FERN = (83, 122, 83)
MINT = (163, 214, 138)
ABYSS = (19, 32, 49)
NAVY = (35, 64, 94)
SKY = (90, 155, 182)
ICE = (178, 219, 217)
PLUM = (46, 36, 58)
HEATHER = (102, 78, 116)
WINE = (85, 38, 55)
RED = (230, 78, 82)
BRASS = (170, 135, 92)
MAHOGANY = (80, 47, 37)
SAGE = (86, 105, 71)
ASH = (81, 88, 97)
CLOUD = (135, 179, 198)
SMOKE = (113, 107, 135)
BLOOD = (130, 36, 52)
TEAL = (63, 119, 124)

COLORS = (INK, COAL, SLATE, STEEL, PAPER, CREAM, OCHRE, AMBER,
          OXIDE, RUST, COPPER, EMBER, ROOT, MOSS, FERN, MINT,
          ABYSS, NAVY, SKY, ICE, PLUM, HEATHER, WINE, RED,
          BRASS, MAHOGANY, SAGE, ASH, CLOUD, SMOKE, BLOOD, TEAL)

# Base, silhouette, surface, indicator, and light for each story location.
SECTORS = (
    (OCHRE, COAL, CREAM, NAVY, PAPER),
    (OXIDE, RUST, COPPER, EMBER, AMBER),
    (ROOT, COAL, MOSS, FERN, AMBER),
    (COAL, INK, SLATE, RED, STEEL),
    (NAVY, ABYSS, SKY, ICE, PAPER),
    (PLUM, COAL, HEATHER, SLATE, CREAM),
    (INK, COAL, WINE, RED, EMBER),
    (ABYSS, NAVY, SKY, AMBER, ICE),
)

WINDOWS = {
    "win": (NAVY, SKY), "ad": (WINE, RED), "start": (NAVY, ICE),
    "exit": (MOSS, MINT), "fall": (RUST, EMBER), "backdrop": (COAL, STEEL),
    "shelter": (MOSS, FERN),
}
