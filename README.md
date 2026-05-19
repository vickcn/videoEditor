# AI Auto Editor Workstation

這是一個給 **Codex + Claude ** 使用的影片粗剪工作站範本。

設計目標：

```text
素材資料夾
  ↓
API Server 掃描、建 timeline、FFmpeg render
  ↓
MCP Server 把剪輯能力包成 Agent tools
  ↓
Codex / Claude 呼叫 tools 做粗剪、局部修改、預覽
  ↓
輸出 rough_cut.mp4 與 selected clips
  ↓
Filmora 做最後字幕、特效、轉場、調色、音樂
```

## 目前包含

- `api_server/`：FastAPI 後端
<!-- - `mcp_server/`：給 Agent 使用的 MCP tools -->
- `web_ui/`：極簡預覽頁
- `.codex/skills/ai-auto-editor/SKILL.md`：Codex 使用的 skill 指令
- `.claude/skills/ai-auto-editor/SKILL.md`：Claude 使用的 skill 指令
- `projects/`：本機剪輯專案資料夾
- `scripts/`：啟動與 smoke test 腳本

## 安裝

```bash
cd videoEditor
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
brew install ffmpeg
```

## 啟動 API Server

```bash
./scripts/start_api.sh
```

API 預設在：

```text
http://localhost:3000
```

健康檢查：

```bash
curl http://localhost:3000/health
```

## 建立專案

```bash
curl -X POST http://localhost:3000/projects \
  -H 'Content-Type: application/json' \
  -d '{"project_id":"demo","title":"Demo 活動粗剪"}'
```

建立後會出現：

```text
projects/demo/
├── input/photos/
├── input/videos/
├── selected/
├── work/
└── output/
```

把照片放到：

```text
projects/demo/input/photos/
```

把影片放到：

```text
projects/demo/input/videos/
```

## 掃描素材

```bash
curl -X POST http://127.0.0.1:3000/projects/demo/scan
```

會產生：

```text
projects/demo/assets.json
```

## 產生粗剪 Timeline

```bash
curl -X POST 'http://127.0.0.1:3000/projects/demo/timeline/auto?max_items=30&photo_duration=3'
```

會產生：

```text
projects/demo/edit_plan.json
```

這個檔案就是你的 AI 剪輯工程檔。

## Render 粗剪

先 dry run 看 FFmpeg 指令：

```bash
curl -X POST http://127.0.0.1:3000/projects/demo/render \
  -H 'Content-Type: application/json' \
  -d '{"dry_run":true}'
```

真的輸出：

```bash
curl -X POST http://127.0.0.1:3000/projects/demo/render \
  -H 'Content-Type: application/json' \
  -d '{"output_name":"rough_cut.mp4"}'
```

輸出位置：

```text
projects/demo/output/rough_cut.mp4
```

## 局部預覽

```bash
curl -X POST http://127.0.0.1:3000/projects/demo/preview-range \
  -H 'Content-Type: application/json' \
  -d '{"start":30,"end":45}'
```

## 啟動 MCP Server

API 先開著，另一個終端機執行：

```bash
./scripts/start_mcp.sh
```

MCP tools 包含：

- `create_project`
- `scan_project_assets`
- `get_project_assets`
- `create_rough_timeline`
- `get_timeline`
- `update_timeline`
- `timeline_operation`
- `render_preview`
- `render_final_rough_cut`

## Codex / Claude 使用方式

請把本專案中的 skill 資料夾放到你的工具會讀取的位置，或直接把 `SKILL.md` 餵給 Codex / Claude。

你可以對 Agent 說：

```text
你現在是 AI Auto Editor 的剪輯助理。請使用 MCP tools 操作專案 demo：
1. 掃描素材
2. 建立 90 秒活動精華 rough timeline
3. 先 dry_run render
4. 回報 edit_plan 的剪輯順序與選用理由
5. 等我確認後再 render final rough cut
```

## Filmora 接續流程

最後交給 Filmora 的建議資料包：

```text
projects/demo/output/rough_cut.mp4
projects/demo/edit_plan.json
projects/demo/assets.json
```

第一版先用 `rough_cut.mp4` 進 Filmora 加字幕、特效、轉場、音樂。若要保留片段可重新移動，下一版可以加 `export_filmora_package`，輸出每段獨立 clips。

## 注意

目前這是 M0/M1 範本，重點是架構可跑與 Agent 可操作，不是完整剪輯軟體。

已完成：

- 專案建立
- 素材掃描
- timeline JSON
- clip insert/remove/trim/move/replace/lock/unlock
- FFmpeg normalize + concat render
- MCP tools

還可以擴充：

- OpenCV 模糊/亮度偵測
- 人臉/人物互動分析
- 重複素材偵測
- 音樂節拍對齊
- Web timeline 拖拉介面
- Filmora package 匯出


## 多來源素材資料夾

素材不一定要放進 `projects/{project_id}/input/`。你可以在建立專案時或建立後註冊多個外部資料夾，系統會只建立索引，不會搬動原始檔。

建立專案時：

```bash
curl -X POST http://127.0.0.1:8000/projects \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "church_event",
    "title": "活動精華",
    "source_dirs": [
      {"path": "~/Desktop/service/ekkelessia/group/20260502", "alias": "相機A", "recursive": true},
      {"path": "/Volumes/T7/活動影片/20260502", "alias": "外接硬碟", "recursive": true}
    ]
  }'
```

建立後新增來源：

```bash
curl -X POST http://127.0.0.1:8000/projects/church_event/sources \
  -H "Content-Type: application/json" \
  -d '{"path": "~/Pictures/Photos Library Export", "alias": "照片匯出", "recursive": true}'
```

再掃描：

```bash
curl -X POST http://127.0.0.1:8000/projects/church_event/scan
```

`assets.json` 會記錄：

- `absolute_path`：原始檔完整路徑
- `source_alias`：來源名稱
- `source_root`：來源根目錄
- `external`：是否為專案外部素材

注意：如果外接硬碟或雲端資料夾沒有掛載，之後 render 會找不到檔案。正式剪輯前建議先確認來源資料夾都可讀。
