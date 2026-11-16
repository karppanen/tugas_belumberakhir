# ============================================================
# Generate Gambar Arsitektur CNN
# ============================================================

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch
from matplotlib.image import imread
import numpy as np


# ============================================================
# CONFIG
# ============================================================

IMAGE_PATH = "openpalm.jpg"
OUTPUT_PATH = "cnn_architecture.png"

plt.rcParams["font.family"] = "Times New Roman"

fig, ax = plt.subplots(figsize=(16, 6))

ax.set_xlim(0, 16)
ax.set_ylim(0, 6)
ax.axis("off")


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def arrow(x1, y1, x2, y2):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle="->",
            mutation_scale=18,
            linewidth=1.5,
            color="black"
        )
    )


def small_arrow(x1, y1, x2, y2):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle="->",
            mutation_scale=10,
            linewidth=1.1,
            color="black",
            zorder=40
        )
    )


def draw_feature_maps(
    x,
    y,
    width,
    height,
    n=6,
    offset_x=0.12,
    offset_y=-0.12
):
    for i in range(n):
        ax.add_patch(
            Rectangle(
                (
                    x + i * offset_x,
                    y + i * offset_y
                ),
                width,
                height,
                facecolor="#F28C28",
                edgecolor="#A85D00",
                linewidth=1.2,
                zorder=i + 1
            )
        )


def connect_layers(x1, ys1, x2, ys2):
    for y1 in ys1:
        for y2 in ys2:
            ax.plot(
                [x1, x2],
                [y1, y2],
                linewidth=0.5,
                alpha=0.5,
                color="gray"
            )


# ============================================================
# SECTION TITLES
# ============================================================

ax.text(
    1.3, 5.4,
    "Input",
    ha="center",
    va="center",
    fontsize=16,
    fontweight="bold"
)

ax.text(
    5.0, 5.4,
    "Feature Extraction",
    ha="center",
    va="center",
    fontsize=16,
    fontweight="bold"
)


# Classification bracket position
classification_left = 9.10
classification_right = 12.15
classification_center = (
    classification_left + classification_right
) / 2

ax.text(
    classification_center,
    5.4,
    "Classification",
    ha="center",
    va="center",
    fontsize=16,
    fontweight="bold"
)

ax.text(
    14.2, 5.4,
    "Output",
    ha="center",
    va="center",
    fontsize=16,
    fontweight="bold"
)


# ============================================================
# SECTION BRACKETS
# ============================================================

# Feature Extraction
ax.plot(
    [2.9, 7.05],
    [5.05, 5.05],
    linewidth=1.5,
    color="black"
)

ax.plot(
    [2.9, 2.9],
    [5.05, 4.82],
    linewidth=1.5,
    color="black"
)

ax.plot(
    [7.05, 7.05],
    [5.05, 4.82],
    linewidth=1.5,
    color="black"
)


# Classification
ax.plot(
    [classification_left, classification_right],
    [5.05, 5.05],
    linewidth=1.5,
    color="black"
)

ax.plot(
    [classification_left, classification_left],
    [5.05, 4.82],
    linewidth=1.5,
    color="black"
)

ax.plot(
    [classification_right, classification_right],
    [5.05, 4.82],
    linewidth=1.5,
    color="black"
)


# ============================================================
# INPUT IMAGE
# ============================================================

img = imread(IMAGE_PATH)

ax.imshow(
    img,
    extent=[0.35, 2.25, 1.8, 4.5],
    aspect="auto"
)

ax.text(
    1.3,
    1.45,
    "Hand Gesture Image",
    ha="center",
    fontsize=11
)


# ============================================================
# FEATURE EXTRACTION
# ============================================================

# ------------------------------------------------------------
# CONVOLUTIONAL LAYER
# ------------------------------------------------------------

# x = horizontal
# y = vertical
conv_x = 2.95
conv_y = 2.75

conv_width = 1.15
conv_height = 1.85

conv_n = 7
conv_offset_x = 0.11
conv_offset_y = -0.10

draw_feature_maps(
    x=conv_x,
    y=conv_y,
    width=conv_width,
    height=conv_height,
    n=conv_n,
    offset_x=conv_offset_x,
    offset_y=conv_offset_y
)

ax.text(
    3.75,
    1.45,
    "Convolutional Layer",
    ha="center",
    fontsize=11
)


# ------------------------------------------------------------
# POOLING LAYER
# ------------------------------------------------------------

# Pooling belum diturunkan
pool_x = 5.65
pool_y = 2.95

pool_width = 0.90
pool_height = 1.40

pool_n = 6
pool_offset_x = 0.09
pool_offset_y = -0.09

draw_feature_maps(
    x=pool_x,
    y=pool_y,
    width=pool_width,
    height=pool_height,
    n=pool_n,
    offset_x=pool_offset_x,
    offset_y=pool_offset_y
)

ax.text(
    6.2,
    1.45,
    "Pooling Layer",
    ha="center",
    fontsize=11
)


# ============================================================
# FEATURE MAP PALING DEPAN
# ============================================================

conv_front_x = conv_x + (conv_n - 1) * conv_offset_x
conv_front_y = conv_y + (conv_n - 1) * conv_offset_y

pool_front_x = pool_x + (pool_n - 1) * pool_offset_x
pool_front_y = pool_y + (pool_n - 1) * pool_offset_y


# ============================================================
# REGION KECIL PADA CONVOLUTION
# ============================================================

region_w = 0.22
region_h = 0.22

region_x = conv_front_x + 0.20
region_y = conv_front_y + 0.20

ax.add_patch(
    Rectangle(
        (region_x, region_y),
        region_w,
        region_h,
        facecolor="#F28C28",
        edgecolor="black",
        linewidth=1.0,
        zorder=31
    )
)


# ============================================================
# CONNECTION CONVOLUTION -> POOLING
# Garis semakin menyempit menuju pooling
# ============================================================

target_x = pool_front_x + 0.18

target_center_y = pool_front_y + 0.34

target_spread = 0.025


# Garis atas
ax.plot(
    [
        region_x + region_w,
        target_x
    ],
    [
        region_y + region_h,
        target_center_y + target_spread
    ],
    linewidth=0.8,
    color="black",
    zorder=30
)


# Garis bawah
ax.plot(
    [
        region_x + region_w,
        target_x
    ],
    [
        region_y,
        target_center_y - target_spread
    ],
    linewidth=0.8,
    color="black",
    zorder=30
)


# ============================================================
# FLATTEN LAYER
# ============================================================

flatten_x = 7.85

flatten_start_y = 1.9
flatten_gap = 0.38
flatten_size = 0.28

for i in range(7):
    ax.add_patch(
        Rectangle(
            (
                flatten_x,
                flatten_start_y + i * flatten_gap
            ),
            flatten_size,
            flatten_size,
            facecolor="#F28C28",
            edgecolor="#A85D00",
            linewidth=1.0
        )
    )

ax.text(
    flatten_x + 0.14,
    1.45,
    "Flatten Layer",
    ha="center",
    fontsize=11
)


# ============================================================
# FULLY CONNECTED NETWORK
# ============================================================

x1 = 9.45
x2 = 10.65
x3 = 11.85


# Biru = 4 node
ys1 = np.linspace(2.15, 3.85, 4)

# Merah = 6 node
ys2 = np.linspace(1.95, 4.05, 6)

# Kuning = 3 node
ys3 = np.linspace(2.3, 3.7, 3)


# ------------------------------------------------------------
# BLUE NODES
# ------------------------------------------------------------

for y in ys1:
    ax.add_patch(
        Circle(
            (x1, y),
            0.11,
            facecolor="#2F80ED",
            edgecolor="black",
            linewidth=0.8
        )
    )


# ------------------------------------------------------------
# RED NODES
# ------------------------------------------------------------

for y in ys2:
    ax.add_patch(
        Circle(
            (x2, y),
            0.11,
            facecolor="#EB5757",
            edgecolor="black",
            linewidth=0.8
        )
    )


# ------------------------------------------------------------
# YELLOW NODES
# ------------------------------------------------------------

for y in ys3:
    ax.add_patch(
        Circle(
            (x3, y),
            0.11,
            facecolor="#F2C94C",
            edgecolor="black",
            linewidth=0.8
        )
    )


# Hubungkan layer
connect_layers(
    x1,
    ys1,
    x2,
    ys2
)

connect_layers(
    x2,
    ys2,
    x3,
    ys3
)


ax.text(
    10.65,
    1.45,
    "Fully Connected Layer",
    ha="center",
    fontsize=11
)


# ============================================================
# OUTPUT
# ============================================================

output_x = 14.15
output_y = 3.0

output_width = 1.8
output_height = 0.6

ax.add_patch(
    Rectangle(
        (
            output_x - output_width / 2,
            output_y - output_height / 2
        ),
        output_width,
        output_height,
        facecolor="white",
        edgecolor="black",
        linewidth=1.3
    )
)

ax.text(
    output_x,
    output_y,
    "Class Label",
    ha="center",
    va="center",
    fontsize=11
)

ax.text(
    output_x,
    1.45,
    "Output",
    ha="center",
    fontsize=11
)


# ============================================================
# ARROWS
# ============================================================

# Input -> Convolution
arrow(
    2.35, 3.0,
    2.85, 3.0
)


# Convolution -> Pooling
# Dikembalikan ke posisi Y = 3.0
small_arrow(
    4.82, 3.0,
    5.34, 3.0
)


# Pooling -> Flatten
arrow(
    7.0, 3.0,
    7.68, 3.0
)


# Flatten -> Fully Connected
arrow(
    8.35, 3.0,
    9.15, 3.0
)


# Fully Connected -> Output
arrow(
    12.15, 3.0,
    13.05, 3.0
)


# ============================================================
# SAVE
# ============================================================

plt.tight_layout()

plt.savefig(
    OUTPUT_PATH,
    dpi=300,
    bbox_inches="tight"
)

plt.show()