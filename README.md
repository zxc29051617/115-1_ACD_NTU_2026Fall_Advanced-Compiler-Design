# NTU Advanced Compiler Design 2026 Fall

這個 repository 收錄臺大 115-1 高等編譯器設計（廖世偉老師、Jserv 老師合開，CSIE 5054）課程的六次作業。

HW1–HW5 延續課程的 [Bril](https://capra.cs.cornell.edu/bril/) intermediate language 與工具鏈，依序做 Local Value Numbering、SSA construction、SSA to LLVM IR 等編譯器前端/中端技術；HW6 是獨立的 LLVM pass 作業，自己從零寫一個新的 optimization pass，把結構對稱的 diamond branch 合併成以 `select` 為主的直線程式碼，並在官方課程 Docker 環境中做正確性測試與統計化的效能評估。

## 專案結構

```
.
├── README.md
├── hw1/                   # 環境建置：安裝並驗證 Bril 工具鏈
├── hw2/                   # Local Value Numbering + 死碼清除
├── hw3/                   # 書面作業（無程式碼）
├── hw4/                   # SSA construction（dominance analysis）
├── hw5/                   # SSA-form Bril 轉 LLVM IR
└── hw6/                   # 自寫 LLVM pass：對稱分支合併，含完整測試與效能評估
```

## HW1：環境建置

路徑：[`hw1/`](hw1)

- 安裝 Bril 工具鏈（`bril2json`、`brili` 等）並驗證環境可用
- `install_bril.sh` 腳本，`info.png`／`test.png` 是驗證安裝成功的畫面截圖

## HW2：Local Value Numbering + 死碼清除

路徑：[`hw2/`](hw2)

- 在 Bril 的 basic block 上做 local value numbering（LVN），消除區塊內的共同子運算式
- 搭配 dead-code elimination，清掉沒有被用到的指令
- `src/`：`form_blocks.py`、`lvn.py`、`local_dce.py`、`util.py`

```
cd hw2
./verify_hw2.sh
```

## HW3：書面作業

路徑：[`hw3/`](hw3)

- 理論題，沒有程式碼
- 報告：[`hw3/r13945041_HW3.pdf`](hw3/r13945041_HW3.pdf)（含 LaTeX 原始檔 `r13945041_HW3.tex`）

## HW4：SSA Construction

路徑：[`hw4/`](hw4)

- 對 Bril 的 CFG 做 dominance analysis（dominator tree、dominance frontier）
- 用 dominance frontier 插入 phi node，把程式轉成 SSA 形式
- `src/`：`cfg.py`、`dominance.py`、`ssa_construct.py`、`is_ssa.py`

```
cd hw4
./verify_hw4.sh
```

## HW5：SSA-form Bril 轉 LLVM IR

路徑：[`hw5/`](hw5)

- 把 SSA 形式的 Bril 程式降級（lower）成 LLVM IR，SSA 的 phi node 對應到 LLVM 自己的 `phi` instruction
- `src/`：`ssa_to_llvm.py`（搭配前幾次作業共用的 `cfg.py`、`dominance.py`、`ssa_construct.py`）

```
cd hw5
./verify_hw5.sh
```

## HW6：對稱 LLVM 分支的 Operand-Level Melding

路徑：[`hw6/`](hw6)

- 從零寫一個 LLVM New Pass Manager 的 `FunctionPass`（沒有呼叫或抄任何既有 pass），把結構對稱的 diamond CFG 合併成以 `select` 為主的直線程式碼，概念上參考 MERIT（ECOOP 2026）
- 用 `freeze` + `select` 處理 poison/undef，避免不安全的推測執行；只在可以證明安全的情況下才拿掉 `nsw`/`nuw`/`exact`/`inbounds` 之類的旗標
- 23 組正確性測試、4 萬次 differential test
- 用 bootstrap 95% CI 做的統計化效能評估，每個設定跑 21 組 paired trial
- 效能數據是在官方課程 Docker image（`ghcr.io/ntu-advanced-compiler/acd-hw6:2026`，LLVM/Clang 23.1.6）裡實際量出來的
- 完整報告：[`hw6/report.pdf`](hw6/report.pdf)；build/test/benchmark 細節見 [`hw6/README.md`](hw6/README.md)

```
cd hw6
docker run --rm -it --mount type=bind,source="$(pwd)",target=/workspace \
  ghcr.io/ntu-advanced-compiler/acd-hw6:2026 bash
# 容器內
bash run.sh
```
