# Data Pipeline Demo

CSVファイルをアップロードし、パイプラインで前処理を行い、テーブルを結合して可視化するGradioデモアプリケーションです。

## 機能概要

### 機能1: Store管理（CSVアップロード・前処理）

- **Store**エンティティを作成し、CSVファイルをアップロード
- 複数のStoreを作成可能
- 1つのStoreに複数のCSVをアップロード可能（同一フォーマットのみ）
- Pipeline（前処理関数チェーン）を設定し、アップロード時に自動適用
- Bronze（生データ）→ Silver（前処理済み）のデータ変換
- Storeのテーブルを閲覧可能

### 機能2: View管理（テーブル結合）

- StoreテーブルまたはViewを任意のキーでOUTER JOIN
- 結合テーブルに対してさらに結合可能（連鎖結合）
- Viewテーブルとして保存
- タイプ指定：「ノーマル」または「時系列」
- 時系列タイプはタイムスタンプカラムを設定
- CSVダウンロード対応

### 機能3: 可視化

- 時系列タイプのViewを折れ線グラフで表示
- カラム値によるフィルタリング
- 複数カラムの同時プロット

---

## アーキテクチャ

### システム構成図

```
┌─────────────────────────────────────────────────────────────────┐
│                        Gradio UI                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │ Store管理   │  │ View管理    │  │ 可視化      │              │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘              │
└─────────┼────────────────┼────────────────┼─────────────────────┘
          │                │                │
          ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Service Layer                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │StoreService │  │ViewService  │  │PipelineServ │              │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘              │
└─────────┼────────────────┼────────────────┼─────────────────────┘
          │                │                │
          ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data Layer                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │  data/                                                   │    │
│  │  ├── stores/{store_id}/                                  │    │
│  │  │   ├── meta.json        # Store設定                    │    │
│  │  │   ├── raw/*.csv        # アップロードされたCSV        │    │
│  │  │   └── table.parquet    # Silverテーブル               │    │
│  │  └── views/{view_id}/                                    │    │
│  │      ├── meta.json        # View設定                     │    │
│  │      └── table.parquet    # 結合テーブル                 │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

### データフロー

```
    ┌──────────┐      ┌──────────┐               ┌──────────────┐
    │  CSV 1   │─────▶│          │   Pipeline    │              │
    └──────────┘      │  Store   │──────────────▶│ Silver Table │
    ┌──────────┐      │ (Bronze) │  (前処理関数)  │  (Parquet)   │
    │  CSV 2   │─────▶│          │               │              │
    └──────────┘      └──────────┘               └──────┬───────┘
                                                        │
    ┌──────────────┐                                    │
    │ Store Table  │──────┐      ┌────────────┐        │
    │      A       │      │      │   OUTER    │        │
    └──────────────┘      ├─────▶│   JOIN     │───────▶│ View Table
    ┌──────────────┐      │      │            │        │
    │ Store/View   │──────┘      └────────────┘        │
    │ Table B      │                                   │
    └──────────────┘                                   │
                                                       ▼
                                          ┌─────────────────────┐
                                          │  時系列グラフ        │
                                          │  (Plotly)           │
                                          └─────────────────────┘
```

### ディレクトリ構造

```
lap_demo/
├── docker-compose.yml          # Docker Compose設定
├── Dockerfile                  # Dockerイメージ定義
├── requirements.txt            # Python依存関係
├── README.md                   # このファイル
├── app/
│   ├── __init__.py
│   ├── main.py                 # Gradioアプリエントリーポイント
│   ├── config.py               # パス設定
│   ├── models/                 # データモデル（Pydantic）
│   │   ├── __init__.py
│   │   ├── store.py            # Storeエンティティ
│   │   └── view.py             # Viewエンティティ
│   ├── pipelines/              # パイプライン機能
│   │   ├── __init__.py
│   │   ├── registry.py         # 関数レジストリ
│   │   └── functions.py        # 開発者定義の前処理関数
│   ├── services/               # ビジネスロジック
│   │   ├── __init__.py
│   │   ├── store_service.py    # Store CRUD・CSV処理
│   │   ├── view_service.py     # View CRUD・結合処理
│   │   └── pipeline_service.py # パイプライン実行
│   ├── ui/                     # Gradio UIコンポーネント
│   │   ├── __init__.py
│   │   ├── store_tab.py        # Store管理タブ
│   │   ├── view_tab.py         # View管理タブ
│   │   └── visualize_tab.py    # 可視化タブ
│   └── utils/
│       ├── __init__.py
│       └── data_utils.py       # CSV/Parquet入出力
├── data/                       # データ永続化ディレクトリ
│   ├── stores/                 # Store毎のデータ
│   └── views/                  # View毎のデータ
├── sample_data/                # テスト用サンプルCSV
│   ├── sales_01.csv
│   ├── sales_02.csv
│   └── products.csv
└── tests/                      # テストコード
```

### エンティティ設計

#### Store

| フィールド | 型 | 説明 |
|------------|-----|------|
| id | str | UUID |
| name | str | Store名 |
| pipeline | list[str] | 適用するパイプライン関数名リスト |
| columns | list[str] | CSVのカラム名（初回アップロード時に設定） |
| created_at | datetime | 作成日時 |

#### View

| フィールド | 型 | 説明 |
|------------|-----|------|
| id | str | UUID |
| name | str | View名 |
| view_type | ViewType | "normal" または "timeseries" |
| timestamp_column | str \| None | 時系列の場合のタイムスタンプカラム |
| source | JoinSource | 結合元情報（左右テーブル、結合キー） |
| columns | list[str] | 結合後のカラム名 |
| created_at | datetime | 作成日時 |

---

## 技術スタック

| 項目 | 技術 |
|------|------|
| UI | Gradio 4.x |
| データ処理 | pandas |
| データ保存 | Parquet (テーブル) + JSON (メタデータ) |
| バリデーション | Pydantic |
| グラフ | Plotly |
| コンテナ | Docker + Docker Compose |
| Python | 3.11 |

---

## 実行方法

### 前提条件

- Docker
- Docker Compose

### 起動

```bash
cd /home/naoki/lap_demo

# ビルド＆起動
docker compose up -d

# ログ確認
docker compose logs -f
```

ブラウザで http://localhost:7860 にアクセス

### 停止

```bash
docker compose down
```

### 再ビルド（コード変更時）

```bash
docker compose down
docker compose build --no-cache
docker compose up -d
```

---

## 利用可能なPipeline関数

開発者が `app/pipelines/functions.py` に定義した関数をUIから選択できます。

| 関数名 | 説明 |
|--------|------|
| `drop_nulls` | NULL値を含む行を削除する |
| `drop_duplicates` | 重複行を削除する |
| `strip_whitespace` | 文字列カラムの前後の空白を削除する |
| `lowercase_columns` | カラム名を小文字に変換する |
| `fill_nulls_zero` | NULL値を0で埋める（数値カラム） |
| `fill_nulls_empty` | NULL値を空文字で埋める（文字列カラム） |
| `parse_datetime` | 日付形式のカラムをdatetime型に変換する |
| `reset_index` | インデックスをリセットする |
| `sort_by_first_column` | 最初のカラムでソートする |

### カスタム関数の追加方法

`app/pipelines/functions.py` に以下の形式で関数を追加：

```python
from app.pipelines.registry import register

@register("function_name", "関数の説明（UIに表示）")
def my_custom_function(df: pd.DataFrame) -> pd.DataFrame:
    # 変換処理
    return df
```

---

## 使い方ガイド

### 1. Storeの作成とCSVアップロード

1. 「Store管理」タブを開く
2. Store名を入力（例: "Sales"）
3. 必要に応じてPipeline関数を選択（複数選択可、順序が実行順）
4. 「Store作成」をクリック
5. 作成したStoreを選択
6. CSVファイルをアップロード
7. テーブルプレビューで結果を確認

### 2. Viewの作成（テーブル結合）

1. 「View管理」タブを開く
2. 結合元テーブル1（左）を選択し、結合キーを選択
3. 結合元テーブル2（右）を選択し、結合キーを選択
4. Viewタイプを選択
   - 時系列の場合はタイムスタンプカラムを選択
5. View名を入力
6. 「View作成（OUTER JOIN）」をクリック

### 3. 可視化（時系列グラフ）

1. 「可視化」タブを開く
2. 時系列タイプのViewを選択
3. 必要に応じてフィルタカラム・値を設定
4. 表示するカラムを選択（複数可）
5. 「グラフ描画」をクリック

---

## サンプルデータでの動作確認

`sample_data/` ディレクトリにテスト用CSVを用意しています。

### sales_01.csv / sales_02.csv（売上データ）
```csv
timestamp,product_id,quantity,price
2024-01-01 10:00:00,P001,5,100
...
```

### products.csv（商品マスタ）
```csv
product_id,product_name,category
P001,Widget A,Electronics
...
```

### 動作確認手順

1. **Store "Sales" を作成**
   - Pipeline: `parse_datetime` を選択
   - `sales_01.csv` → `sales_02.csv` の順にアップロード

2. **Store "Products" を作成**
   - `products.csv` をアップロード

3. **View "SalesWithProducts" を作成**
   - 左: Sales、キー: `product_id`
   - 右: Products、キー: `product_id`
   - タイプ: 時系列
   - タイムスタンプカラム: `timestamp`

4. **可視化**
   - Viewを選択
   - フィルタ: `category` で "Electronics" を選択
   - 表示カラム: `quantity`, `price`
   - グラフ描画

---

## 開発時の注意

### ホットリロード

`docker-compose.yml` でappディレクトリをマウントしているため、コード変更は自動反映されます（Pythonのキャッシュにより反映されない場合はコンテナ再起動）。

### データの永続化

`data/` ディレクトリはDockerボリュームとしてマウントされており、コンテナを削除してもデータは保持されます。

### ログ確認

```bash
docker compose logs -f app
```
