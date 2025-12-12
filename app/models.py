"""models.py
このモジュールはデータベースのモデル定義を含みます。
- Book: 楽天APIから取得した書籍情報を保持するモデル
  - rakuten_item_id にはユニーク制約があり、重複登録を防ぎます
  - keywords は検索に使用したキーワード配列をJSON形式で保存
  - cached_at はキャッシュ有効期限チェック用
"""

from datetime import datetime, timezone
from app import db
import json


class Book(db.Model):
    """楽天ブックスの書籍情報を保持するモデル"""
    __tablename__ = 'book'

    # 主キー
    id = db.Column(db.Integer, primary_key=True)

    # 楽天の一意なアイテムID（重複排除用）
    rakuten_item_id = db.Column(db.String(50), unique=True, nullable=False, index=True)

    # 検索に使用したキーワード（JSON配列として保存）
    keywords = db.Column(db.Text, nullable=False)

    # 書籍情報
    title = db.Column(db.String(500), nullable=False)
    author = db.Column(db.String(255), nullable=True)
    price = db.Column(db.Integer, nullable=True)

    # レビュー情報
    review_score = db.Column(db.Float, nullable=True)
    review_count = db.Column(db.Integer, nullable=False, default=0)

    # 楽天への公開URL
    rakuten_url = db.Column(db.String(500), nullable=False)
    
    # 書籍画像URL（サムネイル表示用）
    image_url = db.Column(db.String(500), nullable=True)

    # キャッシュ作成日時（TTL確認用）
    cached_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<Book {self.rakuten_item_id}: {self.title}>'

    def set_keywords(self, keywords_list):
        """キーワードリストをJSON文字列で保存"""
        self.keywords = json.dumps(keywords_list, ensure_ascii=False)

    def get_keywords(self):
        """JSON文字列からキーワードリストを取得"""
        return json.loads(self.keywords) if self.keywords else []


class SearchHistory(db.Model):
    """検索履歴を保持するモデル"""
    __tablename__ = 'search_history'

    # 主キー
    id = db.Column(db.Integer, primary_key=True)

    # 検索パラメータ
    search_text = db.Column(db.String(500), nullable=True)  # フリーテキスト検索
    keywords = db.Column(db.Text, nullable=True)  # キーワード（JSON配列）
    category = db.Column(db.String(100), nullable=True)  # カテゴリ
    
    # 検索結果
    results_count = db.Column(db.Integer, nullable=True)  # 検索結果件数
    
    # タイムスタンプ
    timestamp = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<SearchHistory {self.id}: {self.search_text or self.keywords} at {self.timestamp}>'

    def set_keywords(self, keywords_list):
        """キーワードリストをJSON文字列で保存"""
        self.keywords = json.dumps(keywords_list, ensure_ascii=False) if keywords_list else None

    def get_keywords(self):
        """JSON文字列からキーワードリストを取得"""
        return json.loads(self.keywords) if self.keywords else []