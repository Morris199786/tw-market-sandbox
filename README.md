# VC-P2 獨立研究 Sandbox

本庫只用於研究、歷史回測，不含正式網站部署、推播、個人帳戶或憑證。所有修改留在本庫，禁止修改正式來源庫。

## 內容
- personal/engine.mjs + costs.mjs：正式交易決策與成本參考（獨立快照）。
- scripts/update_stock_trend.py、vcp2_d500_pool.py、assets/fz14-core.js：正式選股與大盤模型原始碼參考；網站資料抓取依賴未移植，不直接執行。
- research/annual_marketcap_fixed.py + scripts/rebuild_ai_m7.py：歷史研究引擎，沿用 D500+熱力圖 A 版；configure_pool.py 套用原回測設定，會修改工作目錄中的研究引擎，勿在已修改的工作目錄重複執行。
- vcp2-strategy-guide.html：正式策略說明快照。
- 2019–2026 歷史輸入：原始公開 GitHub Actions run 48253016717 四份 continuous-input-p*；包含 2018-11 暖機，截止 2026-12-02。原始檔案並未直接寫入 Git，下載有效期限 2027-03-09。

## 回測
Actions → Independent VC-P2 baseline → Run workflow。工作流程只下載歷史輸入並回測，權限只讀，無正式部署。跨庫下載若遭權限拒絕，請由有權限的人下載四份原始 ZIP，解壓到 inputs/continuous-input-p2019_2020 等四個同名目錄，再於本庫根目錄執行：
```
pip install -r requirements.txt
python research/merge_inputs.py
POOL_SIZE=A POOL_MODE=union python research/configure_pool.py
python research/annual_marketcap_fixed.py
```
原始下載：https://github.com/Morris199786/tw-market-monitor/actions/runs/48253016717

基準：600萬、融資6.25%、元大2.8折、歷史 D500+固定熱力圖。歷史研究引擎並不等同已證明與最新正式引擎逐日完全一致；需驗證回測及交易結果後才能確認。請在 dev/v1.5 分支研究，不修改 main 基準。公開庫請勿存放任何秘密或個人資料。
