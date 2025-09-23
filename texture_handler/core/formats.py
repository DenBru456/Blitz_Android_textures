# This file centralizes all known texture format mappings from external tools.

# =============================================================================
# --- PVRTexLib Custom Format Identifiers ---
# =============================================================================
A8_FORMAT = ord('a') + (8 << 32)
L8_FORMAT = ord('l') + (8 << 32)
REVERSE_FORMAT_MAP = {A8_FORMAT: "A8", L8_FORMAT: "L8"}

# =============================================================================
# --- PVRTexLib API Format Maps (for metadata reading) ---
# =============================================================================
# Transcribed from PVRTexLibDefines.h and PVRTexLib.h

def PVRTGENPIXELID4(c1, c2, c3, c4, b1, b2, b3, b4):
    """Helper to generate 64-bit PVR pixel format IDs for uncompressed types."""
    return (
        (c1) + (c2 << 8) + (c3 << 16) + (c4 << 24) +
        (b1 << 32) + (b2 << 40) + (b3 << 48) + (b4 << 56)
    )

RGBA_8888_ID = PVRTGENPIXELID4(ord('r'), ord('g'), ord('b'), ord('a'), 8, 8, 8, 8)
BGRA_8888_ID = PVRTGENPIXELID4(ord('b'), ord('g'), ord('r'), ord('a'), 8, 8, 8, 8)
ARGB_8888_ID = PVRTGENPIXELID4(ord('a'), ord('r'), ord('g'), ord('b'), 8, 8, 8, 8)
ABGR_8888_ID = PVRTGENPIXELID4(ord('a'), ord('b'), ord('g'), ord('r'), 8, 8, 8, 8)

PVR_PIXEL_FORMAT_MAP = {
    # Compressed Formats from Enum PVRTLPF_
    0: 'PVRTCI_2bpp_RGB', 1: 'PVRTCI_2bpp_RGBA', 2: 'PVRTCI_4bpp_RGB', 3: 'PVRTCI_4bpp_RGBA',
    4: 'PVRTCII_2bpp', 5: 'PVRTCII_4bpp', 6: 'ETC1', 7: 'DXT1/BC1', 8: 'DXT2',
    9: 'DXT3/BC2', 10: 'DXT4', 11: 'DXT5/BC3', 12: 'BC4', 13: 'BC5', 14: 'BC6',
    15: 'BC7', 16: 'UYVY_422', 17: 'YUY2_422', 18: 'BW1bpp', 19: 'SharedExponentR9G9B9E5',
    20: 'RGBG8888', 21: 'GRGB8888', 22: 'ETC2_RGB', 23: 'ETC2_RGBA', 24: 'ETC2_RGB_A1',
    25: 'EAC_R11', 26: 'EAC_RG11', 27: 'ASTC_4x4', 28: 'ASTC_5x4', 29: 'ASTC_5x5',
    30: 'ASTC_6x5', 31: 'ASTC_6x6', 32: 'ASTC_8x5', 33: 'ASTC_8x6', 34: 'ASTC_8x8',
    35: 'ASTC_10x5', 36: 'ASTC_10x6', 37: 'ASTC_10x8', 38: 'ASTC_10x10', 39: 'ASTC_12x10',
    40: 'ASTC_12x12', 41: 'ASTC_3x3x3', 42: 'ASTC_4x3x3', 43: 'ASTC_4x4x3', 44: 'ASTC_4x4x4',
    45: 'ASTC_5x4x4', 46: 'ASTC_5x5x4', 47: 'ASTC_5x5x5', 48: 'ASTC_6x5x5', 49: 'ASTC_6x6x5',
    50: 'ASTC_6x6x6', 51: 'BASISU_ETC1S', 52: 'BASISU_UASTC', 53: 'RGBM', 54: 'RGBD',
    55: 'PVRTCI_HDR_6bpp', 56: 'PVRTCI_HDR_8bpp', 57: 'PVRTCII_HDR_6bpp', 58: 'PVRTCII_HDR_8bpp',
    59: 'VYUA10MSB_444', 60: 'VYUA10LSB_444', 61: 'VYUA12MSB_444', 62: 'VYUA12LSB_444',
    63: 'UYV10A2_444', 64: 'UYVA16_444', 65: 'YUYV16_422', 66: 'UYVY16_422',
    67: 'YUYV10MSB_422', 68: 'YUYV10LSB_422', 69: 'UYVY10MSB_422', 70: 'UYVY10LSB_422',
    71: 'YUYV12MSB_422', 72: 'YUYV12LSB_422', 73: 'UYVY12MSB_422', 74: 'UYVY12LSB_422',
    # 3-Plane (Planar) YUV
    270: 'YUV_3P_444', 271: 'YUV10MSB_3P_444', 272: 'YUV10LSB_3P_444', 273: 'YUV12MSB_3P_444',
    274: 'YUV12LSB_3P_444', 275: 'YUV16_3P_444', 276: 'YUV_3P_422', 277: 'YUV10MSB_3P_422',
    278: 'YUV10LSB_3P_422', 279: 'YUV12MSB_3P_422', 280: 'YUV12LSB_3P_422', 281: 'YUV16_3P_422',
    282: 'YUV_3P_420', 283: 'YUV10MSB_3P_420', 284: 'YUV10LSB_3P_420', 285: 'YUV12MSB_3P_420',
    286: 'YUV12LSB_3P_420', 287: 'YUV16_3P_420', 288: 'YVU_3P_420',
    # 2-Plane (Biplanar/Semi-planar) YUV
    480: 'YUV_2P_422', 481: 'YUV10MSB_2P_422', 482: 'YUV10LSB_2P_422', 483: 'YUV12MSB_2P_422',
    484: 'YUV12LSB_2P_422', 485: 'YUV16_2P_422', 486: 'YUV_2P_420', 487: 'YUV10MSB_2P_420',
    488: 'YUV10LSB_2P_420', 489: 'YUV12MSB_2P_420', 490: 'YUV12LSB_2P_420', 491: 'YUV16_2P_420',
    492: 'YUV_2P_444', 493: 'YVU_2P_444', 494: 'YUV10MSB_2P_444', 495: 'YUV10LSB_2P_444',
    496: 'YVU10MSB_2P_444', 497: 'YVU10LSB_2P_444', 498: 'YVU_2P_422', 499: 'YVU10MSB_2P_422',
    500: 'YVU10LSB_2P_422', 501: 'YVU_2P_420', 502: 'YVU10MSB_2P_420', 503: 'YVU10LSB_2P_420',

    # Uncompressed Formats from Macros (channel names 'r', 'g', 'b', 'a', 'l', 'i')
    RGBA_8888_ID: 'RGBA_8888',
    BGRA_8888_ID: 'BGRA_8888',
    ARGB_8888_ID: 'ARGB_8888',
    ABGR_8888_ID: 'ABGR_8888',
    PVRTGENPIXELID4(ord('r'), ord('g'), ord('b'), 0, 8, 8, 8, 0): 'RGB_888',
    PVRTGENPIXELID4(ord('b'), ord('g'), ord('r'), 0, 8, 8, 8, 0): 'BGR_888',
    PVRTGENPIXELID4(ord('r'), ord('g'), ord('b'), 0, 5, 6, 5, 0): 'RGB_565',
    PVRTGENPIXELID4(ord('r'), ord('g'), ord('b'), ord('a'), 5, 5, 5, 1): 'RGBA_5551',
    PVRTGENPIXELID4(ord('r'), ord('g'), ord('b'), ord('a'), 4, 4, 4, 4): 'RGBA_4444',
    PVRTGENPIXELID4(ord('l'), ord('a'), 0, 0, 8, 8, 0, 0): 'LA_88',
    PVRTGENPIXELID4(ord('l'), 0, 0, 0, 8, 0, 0, 0): 'L_8',
    PVRTGENPIXELID4(ord('a'), 0, 0, 0, 8, 0, 0, 0): 'A_8',
}


DXGI_FORMAT_MAP = {
    71: 'BC1_UNORM', 72: 'BC1_UNORM_SRGB', 74: 'BC2_UNORM', 75: 'BC2_UNORM_SRGB',
    77: 'BC3_UNORM', 78: 'BC3_UNORM_SRGB', 80: 'BC4_UNORM', 81: 'BC4_SNORM',
    83: 'BC5_UNORM', 84: 'BC5_SNORM', 95: 'BC6H_UF16', 96: 'BC6H_SF16',
    98: 'BC7_UNORM', 99: 'BC7_UNORM_SRGB'
}

VULKAN_FORMAT_MAP = {
    131: 'BC1_RGB_UNORM_BLOCK', 132: 'BC1_RGB_SRGB_BLOCK', 133: 'BC1_RGBA_UNORM_BLOCK', 134: 'BC1_RGBA_SRGB_BLOCK',
    135: 'BC2_UNORM_BLOCK', 136: 'BC2_SRGB_BLOCK', 137: 'BC3_UNORM_BLOCK', 138: 'BC3_SRGB_BLOCK',
    139: 'BC4_UNORM_BLOCK', 140: 'BC4_SNORM_BLOCK', 141: 'BC5_UNORM_BLOCK', 142: 'BC5_SNORM_BLOCK',
    143: 'BC6H_UFLOAT_BLOCK', 144: 'BC6H_SFLOAT_BLOCK', 145: 'BC7_UNORM_BLOCK', 146: 'BC7_SRGB_BLOCK',
    147: 'ASTC_4x4_UNORM_BLOCK', 148: 'ASTC_4x4_SRGB_BLOCK', 149: 'ASTC_5x4_UNORM_BLOCK', 150: 'ASTC_5x4_SRGB_BLOCK',
    151: 'ASTC_5x5_UNORM_BLOCK', 152: 'ASTC_5x5_SRGB_BLOCK', 153: 'ASTC_6x5_UNORM_BLOCK', 154: 'ASTC_6x5_SRGB_BLOCK',
    155: 'ASTC_6x6_UNORM_BLOCK', 156: 'ASTC_6x6_SRGB_BLOCK', 157: 'ASTC_8x5_UNORM_BLOCK', 158: 'ASTC_8x5_SRGB_BLOCK',
    159: 'ASTC_8x6_UNORM_BLOCK', 160: 'ASTC_8x6_SRGB_BLOCK', 161: 'ASTC_8x8_UNORM_BLOCK', 162: 'ASTC_8x8_SRGB_BLOCK',
    163: 'ASTC_10x5_UNORM_BLOCK', 164: 'ASTC_10x5_SRGB_BLOCK', 165: 'ASTC_10x6_UNORM_BLOCK', 166: 'ASTC_10x6_SRGB_BLOCK',
    167: 'ASTC_10x8_UNORM_BLOCK', 168: 'ASTC_10x8_SRGB_BLOCK', 169: 'ASTC_10x10_UNORM_BLOCK', 170: 'ASTC_10x10_SRGB_BLOCK',
    171: 'ASTC_12x10_UNORM_BLOCK', 172: 'ASTC_12x10_SRGB_BLOCK', 173: 'ASTC_12x12_UNORM_BLOCK', 174: 'ASTC_12x12_SRGB_BLOCK'
}

# =============================================================================
# --- NVIDIA Texture Tools Format Maps ---
# =============================================================================

NVTT_FORMAT_MAP = {
    # From nvtt_lowlevel.h enum nvtt::Format
    0: 'Format_RGB/RGBA', 1: 'Format_DXT1/BC1', 2: 'Format_DXT1a/BC1a',
    3: 'Format_DXT3/BC2', 4: 'Format_DXT5/BC3', 5: 'Format_DXT5n/BC3n',
    6: 'Format_BC4', 7: 'Format_BC4S', 8: 'Format_ATI2', 9: 'Format_BC5',
    10: 'Format_BC5S', 11: 'Format_DXT1n', 12: 'Format_CTX1', 13: 'Format_BC6U',
    14: 'Format_BC6S', 15: 'Format_BC7', 16: 'Format_BC3_RGBM',
    17: 'Format_ASTC_LDR_4x4', 18: 'Format_ASTC_LDR_5x4', 19: 'Format_ASTC_LDR_5x5',
    20: 'Format_ASTC_LDR_6x5', 21: 'Format_ASTC_LDR_6x6', 22: 'Format_ASTC_LDR_8x5',
    23: 'Format_ASTC_LDR_8x6', 24: 'Format_ASTC_LDR_8x8', 25: 'Format_ASTC_LDR_10x5',
    26: 'Format_ASTC_LDR_10x6', 27: 'Format_ASTC_LDR_10x8', 28: 'Format_ASTC_LDR_10x10',
    29: 'Format_ASTC_LDR_12x10', 30: 'Format_ASTC_LDR_12x12',
}

# =============================================================================
# --- Encoder Format Strings (for UI and command generation) ---
# =============================================================================
PVRTT_ENCODER_FORMATS = {
    "ASTC": [
        "ASTC_4x4", "ASTC_5x4", "ASTC_5x5", "ASTC_6x5", "ASTC_6x6", "ASTC_8x5", 
        "ASTC_8x6", "ASTC_8x8", "ASTC_10x5", "ASTC_10x6", "ASTC_10x8", "ASTC_10x10", 
        "ASTC_12x10", "ASTC_12x12", "ASTC_3x3x3", "ASTC_4x3x3", "ASTC_4x4x3", 
        "ASTC_4x4x4", "ASTC_5x4x4", "ASTC_5x5x4", "ASTC_5x5x5", "ASTC_6x5x5", 
        "ASTC_6x6x5", "ASTC_6x6x6"
    ],
    "PVRTC": [
        "PVRTCI_2bpp_RGB", "PVRTCI_2bpp_RGBA", "PVRTCI_4bpp_RGB", "PVRTCI_4bpp_RGBA",
        "PVRTCII_2bpp", "PVRTCII_4bpp",
        "PVRTCI_HDR_6bpp", "PVRTCI_HDR_8bpp", "PVRTCII_HDR_6bpp", "PVRTCII_HDR_8bpp"
    ],
    "ETC/EAC": ["ETC1", "ETC2_RGB", "ETC2_RGBA", "ETC2_RGB_A1", "EAC_R11", "EAC_RG11"],
    "BC/DXT": ["BC1", "BC2", "BC3", "BC4", "BC5", "DXT2", "DXT4"],
    "Basis Universal": ["BASISU_ETC1S", "BASISU_UASTC"],
    "Other Compressed": ["BW1bpp", "GRGB8888", "RGBD", "RGBG8888", "RGBM", "SharedExponentR9G9B9E5"],
    "YUV": [
        "UYV10A2_444", "UYVA16_444", "UYVY10LSB_422", "UYVY12LSB_422", "UYVY10MSB_422",
        "UYVY12MSB_422", "UYVY16_422", "UYVY_422", "VYUA10LSB_444", "VYUA12LSB_444",
        "VYUA10MSB_444", "VYUA12MSB_444", "YUV10LSB_2P_420", "YUV10LSB_3P_420",
        "YUV12LSB_2P_420", "YUV12LSB_3P_420", "YUV10LSB_2P_422", "YUV10LSB_3P_422",
        "YUV12LSB_2P_422", "YUV12LSB_3P_422", "YUV10LSB_2P_444", "YUV10LSB_3P_444",
        "YUV12LSB_3P_444", "YUV10MSB_2P_420", "YUV10MSB_3P_420", "YUV12MSB_2P_420",
        "YUV12MSB_3P_420", "YUV10MSB_2P_422", "YUV10MSB_3P_422", "YUV12MSB_2P_422",
        "YUV12MSB_3P_422", "YUV10MSB_2P_444", "YUV10MSB_3P_444", "YUV12MSB_3P_444",
        "YUV16_2P_420", "YUV16_2P_422", "YUV16_3P_420", "YUV16_3P_422", "YUV16_3P_444",
        "YUV_2P_420", "YUV_2P_422", "YUV_2P_444", "YUV_3P_420", "YUV_3P_422", "YUV_3P_444",
        "YUY2_422", "YUYV10LSB_422", "YUYV12LSB_422", "YUYV10MSB_422", "YUYV12MSB_422",
        "YUYV16_422", "YVU10LSB_2P_420", "YVU10LSB_2P_422", "YVU10LSB_2P_444",
        "YVU10MSB_2P_420", "YVU10MSB_2P_422", "YVU10MSB_2P_444", "YVU_2P_420",
        "YVU_2P_422", "YVU_2P_444", "YVU_3P_420"
    ]
}

NVTT_ENCODER_FORMATS = {
    "BC/DXT": [
        "BC1", "BC1a", "BC1n", "BC2", "BC3", "BC3n", "BC4", "BC4s", 
        "BC5", "BC5s", "ATI2", "BC3_rgbm"
    ],
    "BC-HDR": ["BC6", "BC6s"],
    "BC7": ["BC7"],
    "ASTC": [
        "ASTC_LDR_4x4", "ASTC_LDR_5x4", "ASTC_LDR_5x5", "ASTC_LDR_6x5",
        "ASTC_LDR_6x6", "ASTC_LDR_8x5", "ASTC_LDR_8x6", "ASTC_LDR_8x8",
        "ASTC_LDR_10x5", "ASTC_LDR_10x6", "ASTC_LDR_10x8", "ASTC_LDR_10x10",
        "ASTC_LDR_12x10", "ASTC_LDR_12x12"
    ],
    "Uncompressed": ["RGBA"]
}