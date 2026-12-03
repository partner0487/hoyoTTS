<p align="center">
  <img src="assets/icon.png" width="128" alt="hoyoTTS 圖示">
</p>

<h1 align="center">hoyoTTS</h1>

<p align="center">擷取原神的遊戲畫面，用 OCR 辨識劇情對話的角色和台詞，再用本機的 GPT-SoVITS 角色語音模型念出來。</p>

<p align="center">
  <img src="assets/game.jpg" width="720" alt="原神劇情對話畫面">
  <br>
  <img src="assets/screenshot.png" width="720" alt="hoyoTTS 介面：辨識出斯露德的台詞，用女聲朗讀">
  <br>
  <sub>上：遊戲裡的劇情對話；下：hoyoTTS 辨識出角色和台詞。斯露德沒有專屬的語音模型，從 NPC 資料判斷是女性，改用女聲朗讀，約 2 秒開口。</sub>
</p>

---

## 動機

在原神等遊戲中，許多支線劇情沒有配音，這對以下群體不太友善：
1. **不識字或視障玩家**：無法閱讀劇情文字。
2. **普通玩家**：長時間閱讀文字容易感到乏味，降低遊戲動力。

hoyoTTS 旨在解決這些問題，自動偵測劇情文字並生成 AI 配音，讓玩家用聽的享受遊戲劇情。

---

## 功能

- **遊戲畫面擷取**：用 Windows Graphics Capture 直接擷取原神視窗，被其他視窗蓋住也拍得到。
- **對話偵測**：靠對話框的金色分隔線判斷是否在劇情對話中，不會念到地圖上的其他文字。
- **角色配音**：依畫面上的角色名找對應的語音模型；找不到的 NPC 用後備聲音（預設「空」），沒有角色名的旁白用「旁白」。找不到模型的 NPC 會判斷男女，分別用男聲或女聲（依序看 NPC 資料表、稱謂如「先生／老闆娘」、名字結尾如「娜／夫」；猜錯可以在「角色對應」一鍵改成男聲或女聲，男女聲用哪個角色也在那裡設定）。遇到還沒下載的角色會查下載清單，有語音包就在紀錄和「角色對應」標示「可下載」，可以一鍵下載；「設定」也能改成自動在背景下載。
- **黑幕旁白**：畫面全黑、中間只有白字（下方有「點擊後繼續」）的過場旁白也會念，用「旁白」的聲音。
- **對話選項**：旅行者的對話選項用旅行者的聲音念（「設定」選哥哥＝空、妹妹＝熒，劇情裡的「旅行者」也跟著用這個聲音）。另外開一個 TTS 伺服器專門念選項（多用約 2.6GB 顯示記憶體），選項跟台詞同時合成，台詞念完馬上接選項；不想多開可以在 `config.json` 的 `server` 設 `"parallel_options": false`。選項伺服器中途斷線時會自動改用主伺服器合成。
- **跟著劇情走**：台詞打字動畫跑完才開始念。快念完時就可以點下一段：這句會念完，下一句同時在背景合成，念完馬上接；很早就點則當作跳過，立刻打斷（「設定」可以調秒數）。劇情結束後自動待機，等下一段對話。
- **邊合成邊念**：長句先合成第一小段就開始念，念的時候再合成剩下的，開口約 1 秒（整句合成完才念要 2～3 秒）。`config.json` 設 `"stream": false` 可以關掉。
- **停頓**：台詞裡的「——」和句中的「…」會停頓一下（GPT-SoVITS 本身只停約 0.2 秒）；台詞念完接旅行者的選項前也會停一下。
- **音量統一**：各角色模型的音量高低不一（差到 4 dB），合成後統一到差不多的音量；同一個角色句子裡的輕重照舊。`config.json` 設 `"normalize": false` 可以關掉。
- **全本機執行**：語音合成跑在自己的顯示卡上，不需要網路 API 或金鑰。
- **自動過劇情**（可選）：念完自動按空白鍵到下一句（黑幕旁白改成點擊畫面），選項念完按 F 選第一個；直接送給原神視窗，不動滑鼠。
- **圖形介面**：藍粉主題；目前狀態（待機中／對話中／合成中／朗讀中）、狀態燈、目前對話、設定、角色對應、模型下載、試聽。「設定」可以調整介面大小（90%～150%，重開後生效）。只能開一個，重複開啟會提示已在執行（兩個會互搶語音伺服器，每句都變慢）。
- **迷你視窗**：按「▣ 迷你視窗」把主視窗整個藏起來（工作列和 Alt+Tab 都看不到，切視窗不會跳出來），改用一個半透明、永遠在最上層的小視窗，顯示狀態和正在念的台詞，有暫停／停止／重念按鈕。開啟時自動放在遊戲螢幕的右上角，也可以拖到別的位置；平常隱藏，偵測到對話才跳出來（不擋遊戲畫面，也不會搶走遊戲的焦點；「設定」可以改成一直顯示）；在上面滾滑鼠滾輪調整透明度；點它不會搶走遊戲的焦點；按 ⤢ 回到主視窗。
- **程式裡直接更新**：標題列顯示目前版本，旁邊的「檢查更新」可以手動檢查（開啟時也會自動檢查）。有新版本時點「有新版本」→「立即更新」，自動下載、核對、換檔、重新開啟，不用自己到 GitHub 重新下載；設定和角色模型都會留著。
- **停止與試聽**：按「停止」只停掉讀遊戲畫面，TTS 伺服器繼續開著，停止時也能在「試聽」分頁試念任何角色的聲音。
- **系統匣圖示**：右下角常駐圖示，左鍵顯示主視窗（視窗被全螢幕遊戲蓋住時也叫得出來），右鍵選單可以切換迷你視窗、暫停朗讀、結束程式。按視窗的 X 會詢問要縮到這裡還是結束程式（可以記住選擇，「設定」裡也能改）。

---

## 系統需求

- Windows 10/11（64 位元）
- **NVIDIA 顯示卡**，驅動程式 **570 版以上**（[下載最新驅動](https://www.nvidia.com/drivers/)）；顯示記憶體至少 6GB，建議 8GB 以上（遊戲本身也要用）。在 RTX 4090 上一句約 1–2 秒開始念
- 原神 PC 版，**繁體中文**介面，16:9 畫面（以 1920×1080 量測，其他 16:9 解析度會等比換算）
- 硬碟空間：程式約 10GB；角色模型每個約 220MB（全部約 52GB，可以只下載需要的）。**建議放在 SSD**，放在傳統硬碟上換角色時載入要十幾秒
- 以**系統管理員身分**執行（開啟時會跳出 UAC）：原神是系統管理員身分，一般權限送給它的快捷鍵和自動過劇情會被 Windows 擋掉

---

## 安裝

### 一般使用者：安裝程式（推薦）

整合包已經包含 Python、PyTorch、GPT-SoVITS 和底模，不用另外安裝任何東西。

1. 到 [Releases](https://github.com/partner0487/hoyoTTS/releases/latest) 下載 `hoyoTTS-Setup-vX.Y.Z.exe`（約 2.5MB）並執行。
   - Windows 跳出「Windows 已保護您的電腦」（SmartScreen）：按「**其他資訊**」→「**仍要執行**」。程式沒有付費的程式碼簽章，所以會出現這個警告。
2. 選安裝位置（預設是剩餘空間最多的硬碟，建議 SSD，路徑可以有中文），按「安裝」。它會從 GitHub 下載整合包（約 4.7GB，中斷了重開可以接著下載）、核對檔案、解壓縮、建立桌面捷徑。
3. 安裝完會自動開啟 hoyoTTS（之後用桌面捷徑或資料夾裡的 `hoyoTTS.exe` 開啟）。跳出 UAC 詢問時按「**是**」（原因見上面的系統需求）。
4. 第一次開啟會檢查顯示卡和驅動，並詢問要不要下載基本的角色聲音（空、荧、旁白、派蒙，約 880MB）。按「是」，下載完會自動暖機。
5. 旅行者選妹妹的話，到「設定」把旅行者改成熒。其他角色可以在「模型下載」分頁下載，或在設定裡開啟「遇到沒有語音包的角色時自動下載」。

不想用安裝程式的話，也可以下載同一個 Release 的**所有**分割檔（`hoyoTTS-vX.Y.Z.7z.001`、`.002`…），放在同一個資料夾，用 [7-Zip](https://www.7-zip.org/) 或 WinRAR 開啟 `.7z.001` 解壓縮，再執行裡面的 `hoyoTTS.exe`。

更新版本：有新版本時，標題列會出現「有新版本」，點它再按「立即更新」就好（也可以按標題列版本號旁的「檢查更新」）。一般只會下載幾 MB 的程式更新檔，換好後自動重新開啟；Python 套件或 GPT-SoVITS 有更新的版本會改下載安裝程式，裝回同一個資料夾。設定和角色模型都會留著。v1.0.0 還沒有這個功能，請用新版的安裝程式裝到同一個資料夾。

### 從原始碼安裝（開發者）

需要 [Anaconda / Miniconda](https://docs.conda.io/)。

```powershell
git clone --recursive https://github.com/partner0487/hoyoTTS.git
cd hoyoTTS

conda create -n hoyoTTS python=3.11 -y
conda activate hoyoTTS
conda install -c conda-forge ffmpeg cmake -y

# PyTorch（CUDA 12.8）
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
pip install torchcodec

# GPT-SoVITS 的依賴
pip install -r GPT-SoVITS/extra-req.txt --no-deps
pip install -r GPT-SoVITS/requirements.txt

# hoyoTTS 的依賴（會把 numpy 固定在 2 以下）
pip install -r requirements.txt
# 文字辨識 RapidOCR（要 --no-deps：不然會多裝 opencv-python-headless、把 numpy 升到 2）
pip install --no-deps rapidocr==3.10.0

# GPT-SoVITS 底模、G2PW、NLTK、Open JTalk 字典
python tools/setup_gsv.py
```

已經 clone 過但沒有 `--recursive`：執行 `git submodule update --init`。

想用雙擊開啟：執行 `python tools/make_launcher.py`，會在專案資料夾產生 `hoyoTTS.exe`（跟整合包同一個啟動器，找不到 `runtime\` 時改用 conda 的 hoyoTTS 環境），之後雙擊它即可，不用 `run.bat`。

自己做整合包（需要 [7-Zip](https://www.7-zip.org/)）：

```powershell
python tools/build_package.py E:\hoyoTTS_build --archive
```

會把目前的 conda 環境複製成 `runtime\`、編譯啟動器 `hoyoTTS.exe`，再壓成每份 1.9GB 的分割檔（GitHub Release 單一檔案上限 2GB）。最後產生安裝程式 `hoyoTTS-Setup-v<版本>.exe`（約 2.5MB，內含 7-Zip 與分割檔的 SHA256），跟分割檔一起上傳到同一個版本的 Release。另外每次都會產生程式更新檔 `hoyoTTS-update-v<版本>-r<環境版本>.zip`（只有程式檔），也要上傳：已安裝的使用者在程式裡更新就是下載它。runtime 或 GPT-SoVITS 有變動時，先把 `hoyotts/__init__.py` 的 `RUNTIME_VERSION` 加 1，舊版就會改下載安裝程式重裝。只改程式的小改版可以用 `--update-only` 只做更新檔，再把上一版的安裝程式一起放上去（它會下載上一版的整合包，新使用者裝好後在程式裡更新即可）。角色模型不會放進去（授權禁止二次散布）。

### 下載角色模型

可以在介面的「模型下載」分頁下載，或用指令：

```powershell
python -m hoyotts.voices            # 下載全部（約 52GB，中斷後可續傳）
python -m hoyotts.voices 派蒙 空 旁白  # 只下載指定角色（簡體名）
python -m hoyotts.voices --game 星穹铁道   # 星穹鐵道的模型（118 個，約 36GB）
```

> 星穹鐵道目前只能下載模型，畫面辨識還沒做（需求不大，延後）。

預設存到程式資料夾裡的 `models\`，可以在介面的「設定」改（建議放在 SSD，每個角色約 220MB）。至少要有「空」（或選妹妹的話「荧」）和「旁白」，它們是後備、選項與旁白的預設聲音；第一次開啟時會建議下載空、荧、旁白、派蒙。

下載後可以檢查每個模型能不能用（逐一合成一句短句，全部約 25 分鐘）：

```powershell
python tools/check_models.py
```

已知上游有少數模型缺檔（例如「塔杰·拉德卡尼」少了 SoVITS 權重），這些會自動略過、改用後備聲音。「拉齐」的參考音只有一句「呜呜…」，合成出來幾乎沒聲音，建議在「角色對應」把它指定給別的聲音。合成有隨機性，偶爾某句很短是正常的，重跑一次即可。

---

## 使用

雙擊 `run.bat`，或：

```powershell
conda activate hoyoTTS
python main.py
```

1. 開啟原神（全螢幕或視窗都可以，但**不能最小化**）。
2. 開啟 hoyoTTS，按「開始」（預設開程式就會自動開始）。第一次會花約 30 秒啟動 TTS 伺服器。
3. 進入劇情對話，台詞就會被念出來。快念完時點下一段，下一句會在這句念完後馬上接著念。
4. 劇情結束後狀態變成「待機中」，下一段對話出現時會自動繼續。

| 快捷鍵 | 功能 |
| :-- | :-- |
| Ctrl+F7 | 停止這句 |
| Ctrl+F8 | 暫停／繼續朗讀 |
| Ctrl+F9 | 重念上一句 |

快捷鍵可以在「設定」改。

**hoyoTTS 預設以系統管理員身分執行**：開啟時會跳出 UAC 確認。原神是以系統管理員身分執行的，Windows 會擋掉一般權限程式送給它的快捷鍵和點擊。UAC 按「否」會用一般權限繼續，朗讀照常，但遊戲裡按快捷鍵、自動過劇情可能沒反應。不想被詢問可以用 `python main.py --no-admin`。

### 自動過劇情

勾選按鈕列右邊的「自動過劇情」：台詞念完後按**空白鍵**進到下一句；有選項時，選項念完按 **F** 選第一個。

- 預設直接把按鍵送給原神視窗：不會動到你的滑鼠，也不會打到其他程式；原神在背景（例如你正在看 hoyoTTS）也送得到。
- 「設定 → 播放」可以改：台詞按空白鍵或滑鼠點擊；送出方式「送到原神視窗」或「模擬鍵盤滑鼠」（後者只在原神是前景時才送）。如果送到視窗沒反應，再試試模擬鍵盤滑鼠。
- 你自己先點過去了，它就不會再按（不會跳過下一句）。
- 念完後等多久再按，也在「設定 → 播放 → 自動過劇情」調整（預設 0.6 秒）。
- 沒有動作時紀錄會寫原因（找不到視窗、權限不足、不在前景）。
- 原神以系統管理員身分執行，Windows 會擋掉一般權限程式送給它的輸入，所以這個功能要以系統管理員身分執行。hoyoTTS 開啟時預設就會要求系統管理員權限；如果當時按了「否」，之後勾選這個功能時會再詢問一次。

### 角色對應

遇到沒有模型的角色（例如一般 NPC、你的旅行者名字），會用後備聲音念，並列在「角色對應」分頁。雙擊角色名，選一個模型按「新增」，之後就會用那個聲音。

### 擷取預覽

按「擷取預覽」會顯示目前拍到的畫面，框出角色名、台詞、選項三個辨識區域，並顯示辨識結果。念錯或沒反應時先看這裡。區域座標在 `config.json` 的 `regions`（以 1920×1080 為基準）。

### 不開介面

```powershell
python main.py --nogui
```

---

## 運作方式

```
遊戲視窗 ──WGC──▶ 畫面 ──▶ 偵測對話框分隔線 ──▶ RapidOCR（角色名／台詞／選項）
                                                        │ 繁轉簡、比對角色名
                                                        ▼
            喇叭 ◀── 播放 ◀── GPT-SoVITS api_v2（本機，tts_server.py 啟動）
```

- `hoyotts/capture.py`：擷取遊戲視窗（WGC，失敗時改用 GDI）。
- `hoyotts/dialogue.py`：判斷對話、OCR。用 RapidOCR（PaddleOCR PP-OCRv6 small 模型，CPU）：已經知道文字在哪，自己切出每一行只跑辨識，一行十幾毫秒。讀不到時才改用 Windows OCR（再加上放大、前綴等補救）。設定檔 `"ocr_engine": "windows"` 可以改回只用 Windows OCR。
- `hoyotts/engine.py`：主流程。台詞連續兩幀相同才念（等打字動畫），用相似度比對避免背景動畫造成的 OCR 雜訊重複觸發。
- `hoyotts/voices.py`：角色模型的下載、載入與角色名比對（容忍 OCR 錯一兩個字）。
- `hoyotts/tts.py`：啟動與呼叫 GPT-SoVITS、播放。
- `tts_server.py`：啟動 GPT-SoVITS 的 `api_v2.py`。另外做了幾件事：
  - 關掉 `cudnn.benchmark`（每句長度都不同，開著每句會多 4–5 秒）。
  - 加上 `/stop`，讓玩家點下一句時能中止合成。
  - **角色快取**：換角色時把剛才的模型留在顯示卡上（依顯示記憶體留 1～4 個角色，每個約 0.5GB；環境變數 `HOYOTTS_VOICE_CACHE` 可以指定），兩個角色輪流說話時換回來不用重新載入，每句約快 3～5 秒。開啟時會先載好旁白、派蒙和後備聲音。
  - **底模留在記憶體**：不在快取裡的角色要重新載入時，SoVITS 底模（約 770MB）不再每次從硬碟讀，也跳過用不到的隨機初始化，載入從約 2 秒縮到 0.8 秒（會多用約 0.8GB 記憶體）。
  - 一句台詞切成的幾段一起合成（`config.json` 的 `batch_size`，預設 4），長句約快一半。
  - hoyoTTS 更新後，背景留著的舊版伺服器會自動重開。

---

## 常見問題

- **狀態顯示「遊戲已最小化」**：全螢幕的原神切到其他視窗時會最小化，切回遊戲就會恢復。
- **每句都要十幾秒以上**：確認沒有同時開兩個 hoyoTTS；模型放在傳統硬碟時換角色很慢，移到 SSD 後在「設定」改模型資料夾。
- **第一句很慢**：TTS 伺服器啟動後第一次合成要暖機，之後每句約 2–4 秒；第一次換到某個角色要載入權重，多約 3–4 秒，之後換回來就不用。
- **音質和速度**：`config.json` 的 `sample_steps` 是解碼步數，預設 16（跟 32 聽不出差別，合成快 30–40%）。想要最好的音質可以改回 32；顯示卡較慢的話可以試 8。
- **回報問題**：紀錄會同時存在 `logs/日期.log`（保留 7 天），出問題時附上當天的紀錄檔。
- **某個角色念成別人的聲音**：到「角色對應」把它指定給正確的模型，或下載該角色的模型。

- **工作列圖示**：圖示由 `python tools/make_icon.py` 產生（`assets/icon.ico`）。16～40px 另外畫了簡化版，並依工作列的縮放挑尺寸，多個螢幕縮放不同、以系統管理員身分執行時都不會糊。

---

## 致謝與授權

- 語音合成：[GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS)（MIT）
- 角色模型：[AI Hobbyist](https://www.ai-hobbyist.com/) 的 [GPT-SoVITS_Model_Collection](https://www.modelscope.cn/models/aihobbyist/GPT-SoVITS_Model_Collection)，以 [CC-BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 授權，訓練資料來自 [Genshin_Datasets](https://github.com/AI-Hobbyist/Genshin_Datasets)。**禁止商業用途與二次散布模型。**
- NPC 男女資料表（`hoyotts/data/npc_gender.json`）：從社群整理的公開資料集 [DimbreathBot/AnimeGameData](https://github.com/DimbreathBot/AnimeGameData)（6.7 版，NPC 體型欄位）產生，見 `tools/build_npc_gender.py`。7.0 之後的資料集沒有體型欄位，新 NPC 靠稱謂與名字推測。
- 原神的角色、語音等版權屬於米哈遊。
- OCR：[RapidOCR](https://github.com/RapidAI/RapidOCR)（[PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) 模型）、[screen-ocr](https://github.com/wolfmanstout/screen-ocr)（Windows OCR，備援）

本專案程式碼採用 [MIT 授權](LICENSE)。

---

## 貢獻

歡迎提交 Issue 或 Pull Request 來改進此專案！
如果有任何想法或建議，請聯繫：
- 電子郵件：partner0487@gmail.com
- GitHub：[partner0487](https://github.com/partner0487)
