#pragma once
// Build variants are selected with KIPHONE_* flags. The older POCKET_* names
// still work so existing local build configurations keep compiling.
#if defined(POCKET_B31) && !defined(KIPHONE_B31)
#define KIPHONE_B31
#endif
#if defined(POCKET_LTE) && !defined(KIPHONE_LTE)
#define KIPHONE_LTE
#endif
#if defined(POCKET_PANEL_266) && !defined(KIPHONE_PANEL_266)
#define KIPHONE_PANEL_266
#endif
