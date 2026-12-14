# VC-P2 independent research sandbox

此 Repo 為獨立的公開研究環境；不會部署網站、不連接 Cloudflare、LINE、Telegram、正式帳戶或券商。

## 原始參考與歷史研究
- `model/`：正式主分支選股參考、交易引擎、費率、FZ14、D500設定；供閱讀與比較，不是獨立線上服務。
- `research/`、`scripts/`：既有歷史 VC-P2/N7 研究引擎及 D500＋熱力圖回測設定，來源研究分支 research/vcp2-four-pools-20261210。歷史版本與正式版逐日結果是否完全相同，尚需驗證，不宣稱 V1.4 套件逐位元一致。
- 基準：2019–2026-12-02，暖機自2018-11-01；600萬元、整張、2.8折、融資利率6.25%。歷史回測採既有公司行動與成交假設。
- 資料來源：四個 continuous-input-p* GitHub Actions artifacts，原 run 48253016717。獨立資料快照成功發布後，後續回測僅從本 Repo release 下載。原始資料具限制，包括權息調整及歷史熱力圖成分可能造成的偏差。
- `Actions → Sandbox backtest → Run workflow`：選擇 A（原研究 D500＋熱力圖）、B、C、D。結果輸出為 Actions artifacts。
- 本地：將四個資料包解壓至 `inputs/continuous-input-p2019_2020` 等四個目錄；安裝 requirements，執行 `python research/prepare_inputs.py`、`POOL_SIZE=A POOL_MODE=union python research/configure_pool.py`、`python research/annual_marketcap_fixed.py`。configure_pool 會修改研究腳本，重跑前請恢復乾淨版本。
- 建議在 dev/v1.5 開發分支調整，不修改 baseline。
- 不含正式網站、個人交易、憑證、推播、正式部署。此公開 Repo 的內容任何人可讀。

## 資料快照
初始化工作流程僅嘗試讀取來源公開 artifacts；若 GitHub 跨 Repo token 權限不允許，需由有權限的使用者下載四份 ZIP，再上傳至本 Repo 的 `historical-data-20261202` release（檔名 continuous-input-p2019_2020.zip 等）。不要提供正式網站 token。資料快照建立前，回測無法獨立執行。
