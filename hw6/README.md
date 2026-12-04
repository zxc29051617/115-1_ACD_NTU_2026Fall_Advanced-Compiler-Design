# HW6 MERIT 分支合併實驗

以 MERIT 的 operand-level instruction melding 為基礎，自行實作一個 LLVM New Pass Manager plugin。第一版處理兩條指令序列對稱的分支。兩邊對應的指令只執行一次，相異運算元由 `select` 選取。

參考文獻為 Yuze Li 等人的 *Eliminate Branches by Melding IR Instructions*，ECOOP 2026，DOI 10.4230/LIPIcs.ECOOP.2026.18。

https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECOOP.2026.18

## 目前狀態

這份是 HW6 的開發原型。已在使用者的 Windows Docker 環境，以 Ubuntu LLVM／Clang 18.1.3 成功編譯 C++ pass，並通過全部 23 組測試、20,000 組陣列與 20,000 組除法輸出比較。執行結果來自 `out/tests/results.json`，已彙整至 `validation.json`。

第一輪本機效能量測已完成。simple 案例的 baseline 與 MERIT 最終執行檔完全相同，三種分布的 speedup 信賴區間均包含 1。原始結果與組語保存在 `experiments/initial/`，可作為相同程式碼的控制實驗。

第二輪 simple 與 reverse 的 LLVM 18 實驗也已完成，全部正確性檢查通過，六組效能區間都跨過 1，尚未觀察到相對完整 O2 的明確收益。simple 仍為相同執行檔；reverse 兩個執行檔不同，但 baseline 的 O2 已自行消除資料選擇分支。原始數據、IR、組語及當時的量測腳本保存在 `experiments/local_20261113T080748Z/`。

第三輪 standalone 實測已完成：simple/random 為 2.695x，reverse/random 為 1.949x，兩組區間均高於 1；固定方向及交替方向共四組均退步，區間皆低於 1。原始證據保存在 `experiments/local_20261113T093311Z/`。兩種比較皆已在本機完成，不能以 standalone 的收益主張勝過完整 O2。

下方 `-Benchmark` 指令可重現 standalone（隔離自製 pass 的效果）與 o2（加入完整 O2 後的額外效益）兩種比較，皆涵蓋 simple 和 reverse。目前仍需在 ws1 正式重現，並完成最終報告 PDF。

## 檔案用途

| 檔案 | 用途 |
| --- | --- |
| `src/MeritPass.cpp` | 分支辨識、依賴檢查、運算元選取與 CFG 改寫 |
| `CMakeLists.txt` | 使用已安裝的 LLVM 17 以上開發套件建置 plugin |
| `tests/positive.ll`、`tests/negative.ll` | 應合併與應保留的 IR 案例 |
| `tests/runtime.c`、`tests/run_tests.py` | verifier、結構、重複執行及輸出比較測試 |
| `tests/kernel.ll`、`tests/kernel_reverse.ll` | 相同索引與反向索引的兩種陣列讀取案例 |
| `tests/benchmark.c`、`tests/benchmark.py` | 正確性比對、執行檔比對、計時校準與效能量測 |
| `experiments/initial/` | 第一輪原始量測結果及相同組語的證據 |
| `experiments/local_20261113T080748Z/` | 第二輪完整 O2 量測、IR、組語及當時的腳本 |
| `experiments/local_20261113T093311Z/` | 第三輪 standalone 量測、IR、組語及當時的腳本 |
| `report_draft.tex` | IEEE 雙欄 LaTeX 草稿，明確標示本機數據及 ws1 尚待完成 |
| `run.sh` | Linux 建置與完整測試入口 |
| `test_windows.ps1`、`Dockerfile` | Windows 使用 Docker 的測試入口，容器使用 LLVM 18 |

## Windows 執行

開啟 Docker Desktop 的 Linux 引擎，再在這個資料夾開啟 PowerShell 執行以下指令。第一次會下載 Ubuntu 映像及安裝 LLVM 編譯工具，所需時間與磁碟空間取決於本機快取。

```powershell
powershell -ExecutionPolicy Bypass -File .\test_windows.ps1
```

測試完成後，本機效能試跑可以加上參數。

```powershell
powershell -ExecutionPolicy Bypass -File .\test_windows.ps1 -Benchmark
```

這會量測 standalone 與 o2。若已有完整 O2 的結果，只需補量 standalone：

```powershell
powershell -ExecutionPolicy Bypass -File .\test_windows.ps1 -Benchmark -Pipeline standalone
```

Windows Docker 測試結果可用於開發。作業規定的正式效能數據須在 ws1 取得。

## ws1 執行

先確認伺服器的 LLVM 開發套件和 Clang 版本一致，並能找到 CMake、Ninja 及 Python 3。建置使用 Ninja 與該 LLVM 安裝內的 clang／clang++，預設輸出至 `build-ninja/`。以下以 LLVM 18 為例，依實際安裝名稱調整 `LLVM_CONFIG`。

```bash
LLVM_CONFIG=llvm-config-18 bash run.sh
LLVM_CONFIG=llvm-config-18 bash run.sh --benchmark
```

也可以使用 `bash run.sh --benchmark --pipeline standalone` 單獨補量，或以 `--pipeline o2` 單獨比較完整 O2。

若伺服器用 module 提供 LLVM，先載入課程提供的 module，再以該環境的 `llvm-config` 執行。若另有其他 LLVM 版本，請使用不同 `BUILD_DIR`，避免沿用舊版 CMake 設定。

```bash
LLVM_CONFIG=llvm-config BUILD_DIR=build-ws1 bash run.sh
```

個別 IR 可透過 opt 執行。

```bash
opt-18 -load-pass-plugin ./build-ninja/MeritPass.so -passes=merit \
  -verify-each -S tests/positive.ll -o out.ll
```

## 第一版的範圍

- 共同前驅分成兩個單入口基本區塊，兩者以無條件跳躍回到同一個出口。
- 出口恰好有這兩個前驅。每邊有 1 到 32 條指令，對應指令的 opcode、型別和內部依賴位置相符。
- 支援純量整數二元運算、GEP、一般 load、整數轉型、icmp 和 select。
- volatile、atomic、store、call、浮點／向量操作、額外入口及不相符的依賴會使該分支略過。
- 兩邊 load 的 alignment 使用較小值。新指令會移除兩側特有的算術 flags、GEP flags 和 metadata。
- 目前採結構條件決定是否合併。效能取決於資料分布、增加的 select 和後續編譯流程。論文中的序列對齊、補入指令與 profile 選擇屬於後續擴充方向。

## 演算法與正確性

```text
對每個條件分支
    檢查是否為支援的 diamond 結構
    逐對檢查指令、運算元依賴及出口 PHI
    所有檢查通過後，固定同一個分支條件
    逐對以 select 選取不同的外部運算元
    建立一條合併後的指令，記錄兩側舊值到新值的映射
    用映射結果替換出口 PHI
    改接共同出口，刪除兩個分支區塊
    更新 dominator tree，再檢查下一個候選
```

對原程式有定義的執行，分支條件決定一條路徑。以指令位置歸納，合併後每條指令的外部運算元來自同一條被選路徑，內部運算元來自之前對應的合併結果，因此保持該路徑的值與讀取順序。普通 load 只使用選中的地址。出口 PHI 取得原路徑對應的結果。這個論證依賴完整的預先檢查，以及實作對副作用指令的限制。

移除 `nsw`、`nuw`、`exact`、`inbounds` 等限制會使部分原本產生 poison 的情況變得有定義，符合 LLVM refinement 方向。對有定義的來源執行，結果保持一致。分支條件一次 `freeze` 後共用，確保所有 select 使用相同決策。

對單個候選的指令與 operand/use 檢查需要線性於被檢查資料量的工作，映射使用與兩側指令數相應的空間。實作每次成功合併後重新掃描函式並重建 dominator tree，因此完整 pass 的時間還包含重複掃描與 dominator tree 計算成本。

## 效能實驗

simple 計算 `choices[i] ? p[i] * 3 : q[i] * 5`，reverse 計算 `choices[i] ? p[i] * 3 : q[n-1-i] * 5`。兩者都以 uint64 累加，涵蓋 random、predictable 與 alternating 分支方向。每個案例都有兩種明確分開的比較：

| 比較 | baseline 的 opt pipeline | MERIT 的 opt pipeline | 回答的問題 |
| --- | --- | --- | --- |
| standalone | `verify`，只驗證 IR | `merit` | 單獨套用自製 pass 是否改變效能？ |
| o2 | `default<O2>` | `function(merit),default<O2>` | 加在完整 O2 前是否帶來額外效益？ |

所有版本使用相同 `clang -O2 -Xclang -disable-llvm-passes` backend，C harness 也均以 O2 編譯。standalone 不執行標準中階最佳化，但仍使用相同的 backend 最佳化，因此不是整個編譯流程皆為 O0。完整 O2 的比較保留，兩種比較不得混合彙報。

直接呼叫 `tests/benchmark.py` 時可以用 `--pipeline standalone`、`--pipeline o2` 或預設 `--pipeline all` 選擇。每次執行寫入新的時間戳記目錄，結果結構為 `cases → simple/reverse → profiles → standalone/o2 → benchmarks → distribution`。

腳本先確認 MERIT 確實移除 kernel 的 IR 條件分支，再比較組語、目的檔與執行檔的雜湊。相同執行檔的計時差異會標註為控制實驗。每種分布先校準兩版本共用的 repeats，以至少 0.2 秒為目標，再隨機安排配對執行順序並保留原始時間及校準紀錄。兩版本使用相同資料與 repeats，各分布也使用相同的陣列內容。

reverse 的初步篩選曾使用本機 LLVM 22 與手動等價改寫，其 baseline 保留資料選擇分支。但實際 LLVM 18.1.3 的結果不同：baseline 已將兩側地址合併為一次 `cmov`；自製 pass 版本則分別選取 base 與 index，共兩次 `cmov`。兩邊都只剩空陣列檢查與迴圈控制分支，迴圈正文都是 13 條機器指令。不能僅以 `cmov` 數量推斷執行速度，也不能把 LLVM 22 的篩選結果套用到 LLVM 18。

第二輪本機完整 O2 結果如下。speedup 為 baseline 時間除以 MERIT 時間，大於 1 表示加速；這裡沒有任何一組區間排除 1。

| 案例 | 分布 | 配對 speedup 中位數 | bootstrap 95% 區間 |
| --- | --- | --- | --- |
| simple | random | 0.983x | 0.975–1.022x |
| simple | predictable | 0.997x | 0.977–1.025x |
| simple | alternating | 0.986x | 0.978–1.027x |
| reverse | random | 0.977x | 0.963–1.016x |
| reverse | predictable | 0.979x | 0.927–1.003x |
| reverse | alternating | 0.984x | 0.960–1.054x |

執行時間縮短才代表加速。IR 中指令數或分支減少可以協助解釋結果。正式報告須使用 ws1 的結果，並保留變慢或沒有差異的實驗。

第三輪本機 standalone 結果如下，仍使用相同 backend O2；baseline 只有 IR verifier，自製版本只有 MERIT pass。

| 案例 | 分布 | 配對 speedup 中位數 | bootstrap 95% 區間 |
| --- | --- | --- | --- |
| simple | random | 2.695x | 2.333–2.823x |
| simple | predictable | 0.811x | 0.726–0.846x |
| simple | alternating | 0.718x | 0.700–0.742x |
| reverse | random | 1.949x | 1.659–2.109x |
| reverse | predictable | 0.703x | 0.667–0.788x |
| reverse | alternating | 0.591x | 0.578–0.598x |

這次 standalone 的 baseline 保留資料選擇分支，MERIT 確實將其移除。每輪仍然讀取一次 choice byte 及一次被選中的 uint64，沒有減少動態 load 次數。固定乘法由 baseline 的 `lea` 變為選擇乘數後的 `imul`，資料地址也依賴 `cmov` 的結果。simple 每輪指令數由 true/false 路徑的 9/8 條變為 11 條；reverse 由 10/9 條變為 13 條。

random 加速、規律分布退步，與分支預測成本和額外選擇／相依成本之間的取捨一致。但未量測 branch misses、cycles 或其他硬體計數器，不能將此機制解釋視為已證明的因果分解。這也顯示目前依結構就合併的策略不足以保證收益；未來需有選擇地套用，而 50/50 分支比例本身無法區分 random 與 alternating。

目前結果僅來自兩個人工 microbenchmark、固定一組資料 seed、重複使用同一批陣列的熱快取情境，且未固定 CPU affinity。不能推廣成一般工作負載或整篇 MERIT 論文的效能結果。各 profile 的 repeats 經獨立校準，亦不可直接拿兩次執行的秒數互相比較。

## HW6 規格 v2（2026/12/04 課程公告）更新重點

作業規格在繳交前更新為 v2，以下是對本專案有實質影響的變動：

1. **量測環境新增 Docker 選項**：除了原本的 `ws1`，現在也可以在任何電腦上使用課程提供的官方 Docker image：
   ```
   IMG=ghcr.io/ntu-advanced-compiler/acd-hw6:2026
   docker pull $IMG
   docker run -it --rm -v "$PWD":/home/student/hw $IMG
   ```
   本專案目前隨附的 `Dockerfile` 是自建的 Ubuntu 24.04 + llvm-18 映像，**不是**上面這個官方課程映像，建置與測試都還沒有在官方映像上跑過。正式送交前應改用官方映像重新建置、重新測試一次，並確認其 LLVM/Clang 版本（若是 LLVM 22，`src/MeritPass.cpp` 的 plugin header include 已經用 `#if LLVM_VERSION_MAJOR >= 22` 做了版本判斷，見下方第 7 點之外的修正）。
2. **報告必須附上環境「截圖」**（不是貼文字）：
   - 在 `ws1` 上：`uname -n; date; clang --version; lscpu | grep "Model name"`
   - 在課程 Docker image 內：執行 `hw6-env`，並在截圖下方手寫註明量測所用的主機（例如 "MacBook Air M3, macOS 15"）
   目前 `report_draft.tex` 還沒有這張截圖，必須在實際跑過 ws1 或課程 Docker 之後才能補上，不能用文字代替。
3. **不得用模擬器計時**：先前在 Windows Docker（Docker Desktop + WSL2 後端）跑的是原生 x86_64 容器、不是模擬器，應該符合規定；但正式量測仍建議直接在 ws1 或官方 Docker image 上重新量測一次以求保險。
4. **建議的量測流程（§2.3.3，標示 recommended，非強制）**：官方範例是 `clang -O0 -Xclang -disable-O0-optnone` 產生 IR、baseline 跑 `-passes=mem2reg`、optimized 跑 `-passes=mem2reg,merit`，再用 `llc -O0 -relocation-model=pic -filetype=obj` 分別編譯連結，全程不做任何 backend 最佳化。這與目前 `tests/benchmark.py` 的 standalone 比較（`verify` vs `merit`，backend 固定用 `clang -O2 -Xclang -disable-llvm-passes`）精神一致，差別在於官方版本完全不經過 backend 最佳化，可以排除「O2 backend 自己把 select 轉成 cmov」這個已經在 reverse case 實驗中記錄到的干擾因素。這屬於選配的交叉驗證，非必須補做。
5. **官方建議至少 21 次計時**（"at least 21 runs of at least 100 ms each"），目前 `tests/benchmark.py` 預設 `--trials 11`，但此參數本來就可從命令列調整。**正式量測請加上 `--trials 21`（或更高）**，例如：
   ```bash
   LLVM_CONFIG=llvm-config-18 bash run.sh --benchmark --trials 21
   ```
6. **評分標準變動（對本專案是好消息）**：v2 明確寫出效能提升的大小不重要，只要有統計顯著的真實效果就算分；誠實回報「沒有幫助」的情況、搭配嚴謹的量測方法，一樣可以拿到大部分的分數。目前的實驗誠實記錄了 random 分布下有顯著加速、但 predictable/alternating 分布反而變慢，這在 v2 規則下是加分的嚴謹做法，不用擔心「結果不一致」被扣分。
7. **Custom Optimization 類別新規定**：報告必須明確指出「最接近的既有 LLVM pass 或 analysis」，並聲明沒有呼叫、抄襲它。本專案最接近的既有機制是 LLVM `SimplifyCFG` 的 `SpeculativelyExecuteBB`（把簡單 if/else 轉成 `select`，即「if-conversion」）以及後端的 target-specific `IfConverter`；`report_draft.tex` 已新增「Relation to Existing LLVM Transformations」一節說明這點與 Rule 1（No delegation）的遵循情形。
8. **最終 zip 打包指令（Windows 使用者請特別注意）**：規格明確指出 **PowerShell 的 `Compress-Archive` 會破壞資料夾結構**，請改用跨平台的：
   ```bash
   python3 -m zipfile -c r13945041.zip report.pdf README.md CMakeLists.txt run.sh test_windows.ps1 Dockerfile src tests
   ```
   請在 `hw6_merit/` 這個資料夾「裡面」執行（不要連 `hw6_merit/` 這層資料夾一起壓進去），並且**不要包含 `build/`、`build-ninja/`、`out/`** 這些可重新產生的建置產物。

## HW6 後續交件（2026/12/05 更新：已於官方 Docker 完成量測與編譯）

`report_draft.tex` 已改用**官方課程 Docker image**（`ghcr.io/ntu-advanced-compiler/acd-hw6:2026`，LLVM/Clang 23.1.6）重新建置、跑過全部 23 組正確性測試與 40,000 筆差分測試（全數 PASS），並以 `--trials 21` 量測 standalone 與完整 O2 兩種 profile。原本本機 LLVM 18.1.3 的結果保留在報告的「Historical Local Development Results」一節作為沿革對照，不影響送交評分（evaluate 以官方 Docker 的結果為準）。

官方量測的重點發現：
- standalone：simple/random 加速 3.124x，reverse/random 無顯著差異（區間含 1），其餘 predictable/alternating 組合皆退步。
- 完整 O2：simple 的兩個版本編譯出**位元完全相同**的執行檔（純噪音對照組）；reverse 則在 random 分布下取得統計顯著的 1.411x 加速（區間 [1.261, 1.496] 完全大於 1），但 predictable/alternating 退步到約略減半。

原始結果檔已從 `out/`（會被排除在最終 zip 之外）複製保存到 `experiments/official_20261204T162932745071Z/results.json`。

`report.pdf` 已使用上述官方數據重新編譯完成（`pdflatex`，5 頁，無編譯錯誤，僅有版面排版的 underfull hbox 警告，不影響內容）。**唯一還沒做、需要你手動完成的事**：

1. ~~補填 Fig. 1 圖說裡的 HOST MACHINE 資訊~~ ✅ 已完成：ASUS TUF Gaming A15 (FA507XV)、Windows 11 專業版、插電中（圖說文字已更新，截圖本身不用修改）。
2. ~~確認官方的繳交截止日期~~ ✅ 已確認：**2026/12/19 23:59**（投影片原寫 2025/12/19 是打字錯誤）。
3. **最終打包**：確認第 1 點處理完、`report.pdf` 內容滿意後，在 `hw6_merit/` 資料夾「裡面」執行：
   ```bash
   python3 -m zipfile -c r13945041.zip report.pdf README.md CMakeLists.txt run.sh test_windows.ps1 Dockerfile src tests
   ```
   （不要包含 `build/`、`build-ninja/`、`build-official/`、`out/`。）

這份原型先前以 `hw6_merit_prototype.zip` 提供（內含巢狀 `hw6_merit/` 資料夾，僅供開發參考，非最終繳交格式）。

LLVM 開發文件

https://llvm.org/docs/WritingAnLLVMNewPMPass.html

https://llvm.org/docs/LangRef.html
