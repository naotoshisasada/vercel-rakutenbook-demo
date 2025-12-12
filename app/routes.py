"""routes.py
このモジュールは Flask アプリケーションのルーティングを定義します。
- '/' : トップページ（キーワードボタン＋検索結果テーブル表示）
- '/search' : POST で検索キーワードを受け取り、API検索実行→結果をJSON返却
"""

from flask import render_template, request, jsonify
from app import app, db
from app.models import Book
from app.rakuten_api import search_books
from config import Config
import logging

logger = logging.getLogger(__name__)


@app.route('/')
def index():
    """トップページを表示。キーワード一覧とカテゴリーを渡す"""
    keywords = Config.TECH_KEYWORDS
    categories = Config.CATEGORIES
    return render_template('index.html', keywords=keywords, categories=categories)


@app.route('/search', methods=['POST'])
def search():
    """
    POST で検索キーワード受け取り、API検索実行→結果をJSON返却
    
    新形式 Request JSON:
        {
            "keywords": ["Python", "機械学習"],
            "category": "books"
        }
    
    旧形式 Request JSON:
        {
            "search": "python",
            "category": "all",
            "rating": "all",
            "sort": "Popularity"
        }
    
    Response JSON:
        {
            "success": true,
            "count": 5,
            "books": [...]
        }
    """
    try:
        # 1. リクエストからJSONデータを取得
        data = request.get_json()
        logger.info(f"[/search] Received request: {data}")
        
        # 2. リクエストパラメータを取り出す
        # フリーテキスト検索とキーワード検索の両方に対応
        search_text = data.get('search_text', '').strip()  # フリーテキスト（例: "Python入門"）
        keywords = data.get('keywords', [])  # キーワードリスト（例: ["Python", "Django"]）
        category = data.get('category', 'all')  # カテゴリ（例: "programming"）
        page = data.get('page', 1)  # ページ番号（無限スクロール用、デフォルト: 1）
        
        logger.info(f"[/search] Parsed: search_text='{search_text}', keywords={keywords}, category={category}, page={page}")
        
        # 3. 検索方法を決定（優先順位: フリーテキスト > キーワード）
        if search_text:
            # フリーテキスト検索: ユーザーが検索ボックスに直接入力した場合
            # 例: "機械学習 Python" → そのまま検索
            from app.rakuten_api import search_books_by_text
            logger.info(f"[/search] Calling search_books_by_text with search_text='{search_text}', category={category}, page={page}")
            books = search_books_by_text(search_text, category, page)
        elif keywords and len(keywords) > 0:
            # キーワード検索: ユーザーがキーワードを選択した場合
            # 例: ["Python", "Django"] → AND検索
            logger.info(f"[/search] Calling search_books with keywords={keywords}, category={category}, page={page}")
            books = search_books(keywords, category, page)
        else:
            # エラー: 検索条件が何も指定されていない
            logger.warning(f"[/search] Error: No search criteria provided")
            return jsonify({
                'success': False,
                'error': 'キーワードまたは検索テキストを指定してください'
            }), 400
        
        logger.info(f"[/search] Search returned {len(books)} books")

        # 4. 検索履歴をデータベースに保存（人気キーワード機能で使用）
        try:
            from app.models import SearchHistory
            history = SearchHistory()
            # 検索に使用したパラメータを記録
            history.search_text = search_text if search_text else None
            if keywords and len(keywords) > 0:
                history.set_keywords(keywords)  # キーワードをJSON形式で保存
            history.category = category if category != 'all' else None
            history.results_count = len(books)  # 検索結果の件数
            
            # データベースに保存
            db.session.add(history)
            db.session.commit()
            logger.info(f"[/search] Search history saved: {history}")
        except Exception as e:
            # 履歴保存に失敗しても検索結果は返す（エラーを無視）
            logger.error(f"[/search] Failed to save search history: {str(e)}")

        # 5. 検索結果をJSON形式に変換してフロントエンドに返す
        books_data = [
            {
                'id': book.id,
                'title': book.title,
                'author': book.author or 'Unknown',
                'price': book.price,
                'review_score': book.review_score,
                'review_count': book.review_count,
                'rakuten_url': book.rakuten_url,
                'image_url': book.image_url
            }
            for book in books
        ]

        return jsonify({
            'success': True,
            'count': len(books_data),
            'books': books_data
        })

    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Search failed: {str(e)}'
        }), 500


@app.route('/api/popular-keywords', methods=['GET'])
def get_popular_keywords():
    """
    直近30日の検索履歴から人気キーワードを取得
    
    Returns:
        JSON: {'success': True, 'keywords': ['Python', 'JavaScript', ...]}
    """
    try:
        from datetime import datetime, timedelta, timezone
        from app.models import SearchHistory
        from collections import Counter
        import json
        
        # 30日前の日時を計算
        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
        
        # 直近30日の検索履歴を取得
        recent_searches = SearchHistory.query.filter(
            SearchHistory.timestamp >= thirty_days_ago
        ).all()
        
        # すべてのキーワードを集計
        all_keywords = []
        for search in recent_searches:
            # keywordsフィールド（JSON配列）からキーワードを取得
            if search.keywords:
                try:
                    keywords_list = json.loads(search.keywords)
                    all_keywords.extend(keywords_list)
                except:
                    pass
        
        # キーワードの出現回数をカウント
        keyword_counts = Counter(all_keywords)
        
        # 頻度順に上位10件を取得
        popular_keywords = [keyword for keyword, count in keyword_counts.most_common(10)]
        
        logger.info(f"[/api/popular-keywords] Returning {len(popular_keywords)} popular keywords")
        
        return jsonify({
            'success': True,
            'keywords': popular_keywords
        })
        
    except Exception as e:
        logger.error(f"Error fetching popular keywords: {str(e)}")
        # エラー時は空のリストを返す
        return jsonify({
            'success': True,
            'keywords': []
        })