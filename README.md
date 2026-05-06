# iQOS Tracker Ultimate

ターミナル愛好家のために開発した、iQOS消費量トラッキングTUI兼CLIツール。

PythonとTextualで構築。Vimキーバインド、Waybar連携用JSON出力、Zsh補完など、ハッカーライクな機能を詰め込んだ。

---

## 機能

- **インタラクティブTUI（Textual）**
  - `iqos` を叩くだけでダッシュボードが起動
  - **Vimライクな操作**: `j`/`k` でスクロール、`h`/`l` で左右移動、`1`〜`4` でタブ瞬時切り替え
  - **テーマのホットスワップ**: `t` で `Gruvbox` → `Nord` → `TokyoNight` を再起動なしで切り替え
  - **統計の期間フィルタ**: All Time / Today / This Week / This Month をボタンで切り替え
  - **履歴から削除**: 履歴タブで行を選択してパック登録を削除可能

- **SQLite3による確実なデータ保存と重複防止**
  - 12桁パックコードはUNIQUE制約で二重スキャンを完全ブロック

- **通知機能**
  - 登録成功時に `notify-send` でデスクトップ通知
  - 日次・週次・月次リミットを超えた場合はcritical通知で警告

- **ターミナル・Linux向け拡張機能**
  - **Sparklineグラフ**: 過去7日間の消費推移を `▂▃▅▆▇█` で統計タブに表示
  - **JSONエクスポート**: `iqos stats --json` でWaybar/jq連携用のJSONを出力
  - **Zsh TAB補完**: `_iqos` をfpathに追加するだけでJANコードを全自動補完
  - **自動バックアップ**: 設定した日数間隔で `packs.db` を自動バックアップ（ローテーション付き）

---

## インストール

1. リポジトリをクローン:
   ```bash
   git clone https://github.com/kuroiko0429/iqos-tracker.git
   cd iqos-tracker
   ```

2. 仮想環境を作成して依存パッケージをインストール:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **グローバルインストール:**
   ```bash
   python main.py install
   ```
   > `~/.local/share/iqos-tracker/` にアプリ本体と専用venvが構築され、`~/.local/bin/iqos` として実行ファイルが作成される。インストール後はこのクローンフォルダを削除してOK。

---

## Zsh補完の設定

インストール後、`~/.zshrc` の `compinit` 呼び出しより**前**に追記:

```bash
fpath=(~/.local/share/iqos-tracker $fpath)
autoload -Uz compinit
compinit
```

`source ~/.zshrc` 後に `iqos add <TAB>` でJANコードが補完されれば成功。

---

## 使い方

### TUIモード

```bash
iqos
```

#### キーバインド

| キー | アクション |
| :--- | :--- |
| `1` | Registerタブ |
| `2` | Statisticsタブ |
| `3` | Historyタブ |
| `4` | Settingsタブ |
| `t` | テーマ切り替え (Gruvbox / Nord / TokyoNight) |
| `j` / `k` | 下・上へスクロール |
| `h` / `l` | 左・右へ移動 |
| `q` | 終了 |

### CLIモード

```bash
# 新規パックを登録
iqos add <13桁のJANコード> <12桁のパックコード>

# 統計を表示
iqos stats

# Waybar/jq用にJSONで出力
iqos stats --json | jq '.total_spent'

# データベースをバックアップ
iqos backup
```

---

## 設定（Settingsタブ）

TUI内のSettingsタブからGUI操作で設定可能:

| 項目 | 説明 |
| :--- | :--- |
| Pack Price / Currency Symbol | パック単価と通貨記号 |
| Daily / Weekly / Monthly Limit | 消費リミット（0で無効） |
| Reduction Goal % | 削減目標（0で無効） |
| Notifications | 通知のON/OFFと銘柄名表示 |
| Default Stats Period | 起動時のデフォルト統計期間 |
| History Row Limit | 履歴の表示行数 |
| Default Theme / Tab | 起動時のテーマとタブ |
| Auto Backup Interval | 自動バックアップの間隔（日数、0で無効） |
| Max Backup Files | バックアップ保持最大数 |

---

## ファイル構成

| ファイル | 説明 |
| :--- | :--- |
| `main.py` | アプリ本体（TUIとCLIパーサー） |
| `db.py` | SQLite3操作・集計クエリ・バックアップ |
| `iqos_brands.json` | JANコード → 銘柄名の辞書 |
| `styles.tcss` | Gruvbox / Nord / TokyoNight のTextual CSS |
| `iqos-completion.zsh` / `_iqos` | Zsh自動補完スクリプト |

---

## ライセンス

MIT
