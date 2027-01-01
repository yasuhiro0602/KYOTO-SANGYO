# 京都産業生のミカタ（京都産業大学）

- リポジトリ: https://github.com/yasuhiro0602/KYOTO-SANGYO.git （**未作成**。命名はシリーズ規則＝大文字ローマ字スラッグ：HOSEI / KOMAZAWA / AOKYAMA / KANAGAWA / MUSASHINO / KANSEIGAKUIN / TOKYO-WOMEN-UNI / OHTUMA-WOMEN-UNI に倣い `KYOTO-SANGYO` と決定。2026-12-27 に GitHub API で 404＝未存在を確認済み）
- Web本番: https://kyoto-sangyo-no-mikata.sophianlife.workers.dev/ （preview もあり）
- Bundle ID: `com.kyotosangyo.mikata`（**仮決定**。シリーズ規則 `com.<短縮スラッグ>.mikata`：komazawa/kwansei/kanagawa/wako/otsuma 型。Firebase iOSアプリ登録・Apple App ID 作成の時点でこの値で固定する。後から変えると plist・App ID・プロファイルを全部作り直す）
- アプリ名: 京都産業生のミカタ（Web実名そのまま。ストア名も短いまま）
- SKU: `kyoto-sangyo-mikata` / Services ID: `com.kyotosangyo.mikata.service` / プロファイル名: `Kyoto Sangyo Mikata App Store`（いずれもシリーズ規則からの仮置き）
- Firebase プロジェクトID案: `kyoto-sangyo-no-mikata`（Worker名と一致。kanagawa-no-mikata / musashino-no-mikata 型。作成時に空きを確認）
- 状態: Webはローカル専用（Firebase未接続・`__KSU_LOCAL_ONLY=true`）。TestFlight化の準備状況は `準備-20261227.md`、アカウント側の実行手順は `アカウント側手順-20261227.md` を参照。
