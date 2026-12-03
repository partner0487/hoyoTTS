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

> [!NOTE]
> hoyoTTS 是非官方的粉絲作品，與米哈遊（HoYoverse）無關。它只擷取螢幕畫面來辨識文字，**不讀取遊戲記憶體、不修改遊戲檔案、不注入遊戲程序**。詳見[聲明](#聲明)。

---

## 動機

在原神等遊戲中，許多支線劇情沒有配音，這對以下群體不太友善：
1. **不識字或視障玩家**：無法閱讀劇情文字。
2. **普通玩家**：長時間閱讀文字容易感到乏味，降低遊戲動力。

hoyoTTS 旨在解決這些問題，自動偵測劇情文字並生成 AI 配音，讓玩家用聽的享受遊戲劇情。

---

## 功能

**朗讀**
- 自動辨識劇情對話的角色和台詞，用該角色的 AI 語音念出來；全部在自己的顯示卡上跑，不需要網路 API
- 旅行者的對話選項、黑幕旁白也會念；旅行者可以選哥哥（空）或妹妹（熒）
- 沒有語音模型的 NPC 會判斷男女，用男聲或女聲念，猜錯可以一鍵改
- 約 1～2 秒開口；破折號、刪節號會停頓，各角色音量一致

**跟著劇情走**
- 台詞打完才開始念；快念完時點下一段，會念完這句再接下一句，很早就點則直接跳過
- 自動過劇情（可選）：念完自動按空白鍵，選項念完按 F 選第一個，不動滑鼠
- 全域快捷鍵：停止、暫停、重念

**介面**
- 迷你視窗：半透明、永遠在最上層，只在對話時出現，不擋遊戲
- 系統匣圖示：縮到右下角繼續念
- 遇到還沒下載的角色，一鍵下載它的語音包
- 程式裡直接更新，不用重新下載整個程式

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

用桌面捷徑或資料夾裡的 `hoyoTTS.exe` 開啟（從原始碼安裝的話是 `python main.py`）。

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

沒有語音模型的角色會列在「角色對應」分頁：
- 雙擊角色名，選一個模型按「新增」，之後就用那個聲音。
- NPC 會自動判斷男女（依序看 NPC 資料表、「先生／老闆娘」等稱謂、名字結尾）；猜錯可以按「男聲」或「女聲」改，男女聲各用哪個角色也在這裡設定。
- 下載清單上有語音包的角色會標示「可下載」，選取後按「下載選取的語音包」。

### 迷你視窗與系統匣

- 按「▣ 迷你視窗」：主視窗藏起來，改用遊戲螢幕右上角的小視窗（可以拖動；滾輪調整透明度；按 ⤢ 回主視窗）。平常隱藏，偵測到對話才出現，也不會搶走遊戲的焦點。
- 右下角的系統匣圖示：左鍵叫出主視窗，右鍵可以切換迷你視窗、暫停、結束。按視窗的 X 會問要縮到系統匣還是結束（可以記住選擇）。

### 擷取預覽

按「擷取預覽」會顯示目前拍到的畫面，框出角色名、台詞、選項三個辨識區域，並顯示辨識結果。念錯或沒反應時先看這裡。區域座標在 `config.json` 的 `regions`（以 1920×1080 為基準）。

### 不開介面

```powershell
python main.py --nogui
```

### 進階設定（`config.json`）

| 設定 | 預設 | 說明 |
| :-- | :-- | :-- |
| `server.parallel_options` | `true` | 另開一個 TTS 伺服器專門念選項，跟台詞同時合成（多用約 2.6GB 顯示記憶體） |
| `stream` | `true` | 長句先合成第一段就開始念 |
| `normalize` | `true` | 統一各角色的音量 |
| `sample_steps` | `16` | 解碼步數：32 音質最好但慢 30–40%，顯示卡較慢可以試 8 |
| `batch_size` | `4` | 一句切成的幾段一起合成 |
| `regions` | | 角色名、台詞、選項的辨識區域（以 1920×1080 為基準） |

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
- **回報問題**：紀錄會同時存在 `logs/日期.log`（保留 7 天），出問題時附上當天的紀錄檔。
- **某個角色念成別人的聲音**：到「角色對應」把它指定給正確的模型，或下載該角色的模型。

- **工作列圖示**：圖示由 `python tools/make_icon.py` 產生（`assets/icon.ico`）。16～40px 另外畫了簡化版，並依工作列的縮放挑尺寸，多個螢幕縮放不同、以系統管理員身分執行時都不會糊。

---

## 聲明

- hoyoTTS 是**非官方**的粉絲作品，與米哈遊（miHoYo／HoYoverse）沒有任何關係，也未經其認可或贊助。
- 運作方式和螢幕閱讀器一樣：只擷取遊戲視窗的畫面，用 OCR 辨識畫面上的文字。**不讀取遊戲記憶體、不修改遊戲檔案、不注入遊戲程序、不攔截網路封包。**
- 「自動過劇情」是可選功能，預設關閉。開啟後會對遊戲視窗送出按鍵（空白鍵、F），等同模擬玩家操作。是否使用請自行判斷，並遵守遊戲的服務條款。
- 本軟體依「現狀」提供，不保證沒有錯誤；使用本軟體造成的任何後果（包括帳號相關的問題）由使用者自行承擔。
- 原神的名稱、角色、劇情文字、語音及其他相關內容的版權皆屬於米哈遊。

---

## 致謝與授權

- 語音合成：[GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS)（MIT）
- 角色模型：[AI Hobbyist](https://www.ai-hobbyist.com/) 的 [GPT-SoVITS_Model_Collection](https://www.modelscope.cn/models/aihobbyist/GPT-SoVITS_Model_Collection)，以 [CC-BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 授權，訓練資料來自 [Genshin_Datasets](https://github.com/AI-Hobbyist/Genshin_Datasets)。**禁止商業用途與二次散布模型。**
- NPC 男女資料表（`hoyotts/data/npc_gender.json`）：從社群整理的公開資料集 [DimbreathBot/AnimeGameData](https://github.com/DimbreathBot/AnimeGameData)（6.7 版，NPC 體型欄位）產生，見 `tools/build_npc_gender.py`。7.0 之後的資料集沒有體型欄位，新 NPC 靠稱謂與名字推測。
- OCR：[RapidOCR](https://github.com/RapidAI/RapidOCR)（[PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) 模型）、[screen-ocr](https://github.com/wolfmanstout/screen-ocr)（Windows OCR，備援）

本專案程式碼採用 [MIT 授權](LICENSE)。

---

## 貢獻

歡迎提交 Issue 或 Pull Request 來改進此專案！
如果有任何想法或建議，請聯繫：
- 電子郵件：partner0487@gmail.com
- GitHub：[partner0487](https://github.com/partner0487)
