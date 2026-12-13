# AWS Update Summarizer with Strands Agents

AWS公式の [What's New RSS](https://aws.amazon.com/about-aws/whats-new/recent/feed/) から指定サービスの更新情報を検索し、Amazon BedrockとStrands Agentsで日本語要約する学習用アプリです。

> このリポジトリは個人のハンズオン／ポートフォリオです。本番サービスではありません。

## 主な特徴

- AWS公式RSSだけを検索する、読み取り専用のエージェントツール
- タイトル、公開日、公式URLを含む根拠付き回答
- ユーザー入力の長さ制限と正規化
- RSS取得のタイムアウト・最大サイズ制限・エラー処理
- 外部RSSを非信頼データとして扱うプロンプトインジェクション対策
- セッション単位の簡易クールダウン
- 利用者間で会話履歴を共有しないリクエスト単位のAgent
- AWS SDK標準の認証情報プロバイダーチェーンを利用
- pytest、Ruff、pip-auditを実行するGitHub Actions

## 構成

```text
Browser
  -> Streamlit UI (app.py)
     -> Strands Agent
        -> search_aws_updates tool
           -> AWS What's New RSS (aws_updates.py)
     -> Amazon Bedrock
```

`aws_updates.py` はUIやAWS認証から独立しており、ネットワークを使わずに単体テストできます。

## 必要条件

- Python 3.11以上
- Amazon Bedrockを利用できるAWSアカウント
- 使用モデルに対するBedrockの推論権限

IAM権限は使用モデルに必要な `bedrock:InvokeModel` とストリーミング用権限に限定してください。長期アクセスキーより、IAMロール、AWS IAM Identity Center、短期認証情報を推奨します。

## セットアップ

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

AWS CLI等で認証した後に起動します。

```bash
streamlit run app.py
```

モデルを固定する場合は `BEDROCK_MODEL_ID`、リージョンは `AWS_REGION` で指定できます。未指定時はStrands AgentsのデフォルトBedrockモデルを使用します。設定例は `.env.example` を参照してください。`.env` は自動読込されないため、シェルや安全なシークレット管理機能から環境変数を設定します。

Streamlit Community Cloudを使う場合、ルートレベルのSecretsは環境変数として公開されます。ただし、可能ならアクセスキーを置く方式ではなく、AWS上のワークロードIAMロールを利用できる実行基盤を選んでください。

## テストと静的検査

```bash
pytest -q
ruff check .
pip-audit -r requirements.txt
```

テストではAWSや公開RSSへ接続せず、固定したRSSデータとモック通信を使用します。

## セキュリティと運用上の注意

- `.streamlit/secrets.toml`、`.env`、秘密鍵はGit管理対象外です。
- Dev ContainerではStreamlitのCORS/XSRF防御を無効化していません。
- 簡易クールダウンは本格的な認証・レート制限の代替ではありません。
- インターネットへ公開する場合は、認証、サーバー側レート制限、AWS Budgets、ログ監視を追加してください。
- 生成AIの回答には誤りがあり得ます。必ず回答中のAWS公式URLを確認してください。
- RSSの内容は実行時に取得し、このリポジトリへ複製・保存しません。

## 制約と今後の改善

- 現在のレート制限はStreamlitセッション単位で、複数クライアントを横断しません。
- E2Eテスト、認証、分散レート制限、OpenTelemetry、IaCは未実装です。
- モデル応答品質の定量評価とコスト計測は今後の課題です。

## 出典・権利

- 更新情報: [AWS What's New](https://aws.amazon.com/new/) / [公式RSS](https://aws.amazon.com/about-aws/whats-new/recent/feed/)
- エージェントSDK: [Strands Agents](https://strandsagents.com/)
- UI: [Streamlit](https://streamlit.io/)

AWS、Amazon Bedrockおよび関連する名称はAmazon.com, Inc.またはその関連会社の商標です。本プロジェクトはAWSの公式プロジェクトではありません。

プロジェクト固有のコードは [MIT License](LICENSE) で公開します。依存パッケージにはそれぞれのライセンスが適用されます。
