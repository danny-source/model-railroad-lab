// SPDX-License-Identifier: GPL-3.0-only
// 範例內容來自 DCC-EX 文件（GitHub DCC-EX/dcc-ex.github.io，GPL-3.0），本檔沿用同一授權
// 鐵道模型第 20 課：DCC-EX 官方文件 EXRAIL「Multiple inter-connected trains」範例
// 來源：DCC-EX 文件 exrail/examples.rst（2026-12-08 版），程式照抄，只加中文註解
// 單線、中間一段待避線：B1 A 站、B2 下行待避線、B3 B 站、B4 上行待避線

// 開機時執行：兩列車的起點先佔好
RESERVE(1)      // 一列在 B1
RESERVE(3)      // 一列在 B3
SENDLOCO(3,12)  // 3 號車從序列 12 開始
SENDLOCO(17,34) // 17 號車從序列 34 開始
DONE

SEQUENCE(12) // B1 → B2
  DELAYRANDOM(10000,20000)
  RESERVE(2)
  CLOSE(1)
  FWD(30)
  AFTER(43)
  FREE(1)
  AT(44)
  FOLLOW(23)

SEQUENCE(23) // B2 → B3
  RESERVE(3)
  CLOSE(2)
  FWD(20)
  AT(42)
  STOP
  FREE(2)
  DELAY(15000)
  FOLLOW(34)

SEQUENCE(34) // B3 → B4
  RESERVE(4)
  THROW(2)
  REV(20)
  AFTER(45)
  FREE(3)
  AT(46)
  FOLLOW(41)

SEQUENCE(41) // B4 → B1
  RESERVE(1)
  THROW(1)
  REV(20)
  AT(41)
  STOP
  FREE(4)
  FOLLOW(12)
