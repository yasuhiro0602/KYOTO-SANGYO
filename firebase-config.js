/* 京都産業大学 MIKATA: Firebase設定（プロジェクト kyoto-sangyo-no-mikata、a2023001 で 2026-12-27 作成済み）
   index.html 内 module の firebaseConfig は、この window.__FIREBASE_CONFIG__ を参照する。
   識別子（authDomain / projectId / storageBucket / messagingSenderId / appId）は
   Firebase コンソールの Web アプリ登録値（プロジェクト番号 811666024311）。
   ★ apiKey だけが未取得（ブラウザ側で取得中）。取得後に下記プレースホルダを実値へ
     差し替えるまで、module 側は未接続として安全に倒れる（ログインだけ無効、本体は動作）。 */
window.__FIREBASE_CONFIG__ = {
  apiKey: "AIzaSyA97zE5H4IabyT2G4BGQ2gpQPEwqwVHUH0",
  authDomain: "kyoto-sangyo-no-mikata.firebaseapp.com",
  projectId: "kyoto-sangyo-no-mikata",
  storageBucket: "kyoto-sangyo-no-mikata.firebasestorage.app",
  messagingSenderId: "811666024311",
  appId: "1:811666024311:web:39c44e311ea0e9ff67a372"
};
