"""rakuten_api.py
楽天商品検索API連携モジュール。
- search_books(): 複数キーワードのAND検索を実行
- is_cache_valid(): キャッシュの有効性チェック
- save_or_update_book(): API結果をDBに保存（重複時は更新）
"""

import requests
import logging
from datetime import datetime, timezone, timedelta
from flask import current_app
from app import db
from app.models import Book

# ロガーの設定
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# ハンドラーがない場合は追加
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setLevel(logging.DEBUG)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)


def search_books(keywords_list, category='all', page=1):
    """
    楽天ブックスAPIで書籍を検索する関数（キャッシュ機能付き）
    
    この関数は以下の流れで動作します:
    1. データベースのキャッシュをチェック（7日以内のデータがあれば再利用）
    2. キャッシュがなければ楽天APIを呼び出し
    3. 取得した結果をデータベースに保存（次回のキャッシュ用）
    4. レビュースコア順にソートして返す
    
    Args:
        keywords_list (list): 検索キーワードのリスト
            例: ['Python', '入門'] → 「Python AND 入門」で検索
        category (str): 書籍のカテゴリ（デフォルト: 'all'）
            'all', 'programming', 'web'など（config.pyで定義）
        page (int): ページ番号（デフォルト: 1）
            1ページあたり30件の結果を取得
    
    Returns:
        list: Bookオブジェクトのリスト（レビュースコアの高い順）
            空のリストの場合は検索結果なし
    
    Example:
        >>> books = search_books(['Python', '機械学習'], category='programming', page=1)
        >>> print(f"Found {len(books)} books")
    """
    # 1. 入力チェック: キーワードが空の場合は処理を中断
    if not keywords_list or len(keywords_list) == 0:
        logger.warning("Empty keywords list provided")
        return []

    # 2. キャッシュキーの生成
    # キーワードをソートして結合することで、順序が違っても同じキャッシュを使える
    # 例: ['Python', 'Django'] と ['Django', 'Python'] は同じキャッシュキー
    from datetime import datetime, timedelta, timezone
    from app.models import Book
    
    cache_key = f"{'-'.join(sorted(keywords_list))}_{category}_page{page}"
    logger.info(f"Cache key: {cache_key}")
    
    # 3. キャッシュから検索（7日以内のデータのみ有効）
    cutoff_time = datetime.now(timezone.utc) - timedelta(days=7)
    
    try:
        # データベースから完全一致するキャッシュを検索
        cached_books = Book.query.filter(
            Book.keywords == cache_key,  # キャッシュキーが完全一致
            Book.cached_at >= cutoff_time  # 7日以内のデータ
        ).order_by(Book.review_score.desc()).all()
        
        # キャッシュが見つかった場合は、APIを呼ばずにすぐ返す（高速！）
        if cached_books and len(cached_books) > 0:
            logger.info(f"✓ Cache HIT: Found {len(cached_books)} cached books for '{cache_key}'")
            return cached_books
        else:
            logger.info(f"✗ Cache MISS: No cached results for '{cache_key}'")
    except Exception as e:
        # キャッシュチェックに失敗してもAPIは呼び出す
        logger.warning(f"Cache check failed: {e}, proceeding with API call")
    
    # 4. キャッシュがない場合は楽天APIを呼び出す
    # 複数キーワードを空白で結合すると、楽天APIがAND検索してくれる
    # 例: ['Python', '入門'] → 'Python 入門' → 両方含む書籍を検索
    combined_keyword = ' '.join(keywords_list)
    
    try:
        # 楽天APIを呼び出し（内部関数）
        items = _call_rakuten_api(combined_keyword, category, page)
        if not items:
            logger.warning(f"No results for keywords: {keywords_list}, page: {page}")
            return []
        
        logger.info(f"Found {len(items)} items for keywords '{keywords_list}' in category '{category}'")
        
        # 5. レビュースコアの高い順にソート
        # ユーザーに評価の高い書籍を優先的に表示するため
        items.sort(
            key=lambda x: x.get('reviewAverage', 0) or 0,
            reverse=True  # 降順（高い順）
        )
        
        # 6. データベースに保存（次回のキャッシュ用）
        saved_books = []
        for item in items:
            book = save_or_update_book(item, [cache_key])  # キャッシュキーを保存
            if book:
                saved_books.append(book)
        
        logger.info(f"✓ Saved {len(saved_books)} books to cache")
        return saved_books
    
    except Exception as e:
        logger.error(f"Error searching for keywords '{keywords_list}': {str(e)}")
        raise


def search_books_by_text(search_text, category='all', page=1):
    """
    フリーテキストで書籍を検索する関数
    
    ユーザーが入力した自由なテキストで書籍を検索します。
    内部的にはsearch_books()関数を呼び出すため、
    キャッシュ機能とページネーション機能が利用できます。
    
    Args:
        search_text (str): 検索したいテキスト
            例: 'Python入門', 'データサイエンス'など
        category (str): 書籍のカテゴリ（デフォルト: 'all'）
        page (int): ページ番号（デフォルト: 1）
    
    Returns:
        list: Bookオブジェクトのリスト（レビュースコアの高い順）
    
    Example:
        >>> books = search_books_by_text('機械学習', category='programming')
        >>> print(f"Found {len(books)} books about 機械学習")
    """
    # 入力チェック: 検索テキストが空の場合は処理を中断
    if not search_text:
        logger.warning("Empty search text provided")
        return []
    
    logger.info(f"Searching for text: '{search_text}' in category: '{category}', page: {page}")
    
    # フリーテキストを単一キーワードとして扱い、search_booksを呼び出す
    # これにより以下の機能を自動的に利用できる:
    # - データベースキャッシュ（7日間有効）
    # - ページネーション（無限スクロール対応）
    # - レビュースコア順のソート
    return search_books([search_text], category, page)



def _call_rakuten_api(keyword, category='all', page=1, items_per_page=30):
    """
    楽天ブックス Book Search API を呼び出す
    
    Args:
        keyword (str): 検索キーワード
        category (str): ジャンル値（config.RAKUTEN_GENRE_MAPPING のキー）
        page (int): ページ番号（デフォルト: 1）
        items_per_page (int): 1ページあたりの取得件数（1-30）
    
    Returns:
        list: API応答のアイテムリスト
    """
    # ジャンルから booksGenreId を取得
    books_genre_id = current_app.config['RAKUTEN_GENRE_MAPPING'].get(category)
    logger.info(f"_call_rakuten_api: keyword='{keyword}', category='{category}', page={page}, booksGenreId={books_genre_id}")
    
    params = {
        'applicationId': current_app.config['RAKUTEN_APPLICATION_ID'],
        'affiliateId': current_app.config['RAKUTEN_AFFILIATE_ID'],
        # Use 'title' instead of 'keyword' as 'keyword' parameter does not exist in BooksBookSearch API
        'title': keyword,
        'hits': items_per_page,
        'page': page,
        'sort': 'standard',  # APIデフォルト（標準順）で取得し、アプリケーション側でソートする
    }
    
    # booksGenreId が指定されている場合は追加
    if books_genre_id:
        params['booksGenreId'] = books_genre_id
    
    logger.info(f"Rakuten API params: {params}")

    try:
        response = requests.get(
            current_app.config['RAKUTEN_API_BASE_URL'],
            params=params,
            timeout=10
        )
        # If API returns 4xx/5xx, raise to enter except block where we log body
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as he:
            # Log response body for debugging
            body = None
            try:
                body = response.json()
            except Exception:
                body = response.text
            logger.error(f"API HTTPError {response.status_code} for keyword '{keyword}': {body}")
            raise

        data = response.json()
        items = data.get('Items', [])
        logger.info(f"API call successful for '{keyword}': {len(items)} items returned")

        if len(items) == 0:
            logger.info(f"API response (no items): {data}")

        # 楽天ブックス API のレスポンス形式に合わせて抽出
        return [item.get('Item') for item in items if item.get('Item')]

    except requests.exceptions.Timeout:
        logger.error(f"API call timeout for keyword '{keyword}'")
        raise Exception(f"API timeout for keyword '{keyword}'")
    except requests.exceptions.HTTPError as he:
        # Re-raise with more context
        raise Exception(f"API HTTP error: {str(he)}")
    except requests.exceptions.RequestException as e:
        logger.error(f"API call failed for keyword '{keyword}': {str(e)}")
        raise Exception(f"API error: {str(e)}")


def _call_rakuten_api_with_params(search_params, category='all', items_per_page=30):
    """
    指定されたパラメータで楽天APIを呼び出す（汎用版）
    
    Args:
        search_params (dict): 検索パラメータ（例: {'title': 'Python'} または {'author': '山田'}）
        category (str): ジャンル値
        items_per_page (int): 取得件数
    
    Returns:
        list: APIレスポンスのアイテムリスト
    """
    books_genre_id = current_app.config['RAKUTEN_GENRE_MAPPING'].get(category)
    
    params = {
        'applicationId': current_app.config['RAKUTEN_APPLICATION_ID'],
        'affiliateId': current_app.config['RAKUTEN_AFFILIATE_ID'],
        'hits': items_per_page,
        'sort': 'standard',
    }
    
    # 検索パラメータを追加
    params.update(search_params)
    
    # ジャンルIDを追加
    if books_genre_id:
        params['booksGenreId'] = books_genre_id
    
    logger.debug(f"API params: {params}")
    
    try:
        response = requests.get(
            current_app.config['RAKUTEN_API_BASE_URL'],
            params=params,
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        items = data.get('Items', [])
        logger.debug(f"API returned {len(items)} items")
        return [item.get('Item') for item in items if item.get('Item')]
    except requests.exceptions.HTTPError as he:
        logger.error(f"API HTTP error: {str(he)}")
        return []
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed: {str(e)}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return []



def is_cache_valid(book):
    """
    書籍のキャッシュが有効かチェック
    
    Args:
        book (Book): Bookモデルインスタンス
    
    Returns:
        bool: True=キャッシュ有効、False=キャッシュ無効
    """
    if not book or not book.cached_at:
        return False

    cache_expiry = book.cached_at + timedelta(seconds=current_app.config['CACHE_TTL_SECONDS'])
    is_valid = datetime.now(timezone.utc) < cache_expiry

    return is_valid


def save_or_update_book(api_item, keywords_list):
    """
    API結果をDBに保存（既存レコードは更新）
    重複排除：rakuten_item_idユニーク制約により、重複時は更新
    
    Args:
        api_item (dict): 楽天APIから取得したアイテム情報
        keywords_list (list): 検索に使用したキーワードリスト
    
    Returns:
        Book: 保存されたBookモデルインスタンス、またはNone
    """
    try:
        # Use ISBN as unique identifier (itemId does not exist in BooksBookSearch API response)
        item_id = api_item.get('isbn')
        if not item_id:
            logger.warning("API item missing isbn")
            return None

        # 既存レコード確認
        book = Book.query.filter_by(rakuten_item_id=item_id).first()

        if book:
            # 既存レコード：更新
            logger.debug(f"Updating existing book: {item_id}")
        else:
            # 新規レコード：作成
            book = Book(rakuten_item_id=item_id)
            logger.debug(f"Creating new book: {item_id}")

        # 共通フィールド更新
        book.title = api_item.get('title', 'N/A')
        book.author = api_item.get('author', None)
        book.price = api_item.get('itemPrice', None)
        book.review_score = api_item.get('reviewAverage', None)
        book.review_count = api_item.get('reviewCount', 0)
        # アフィリエイトURLを優先的に使用、なければ通常のitemUrlを使用
        book.rakuten_url = api_item.get('affiliateUrl') or api_item.get('itemUrl', '')
        book.image_url = api_item.get('mediumImageUrl', None)  # 120x120のサムネイル画像
        book.cached_at = datetime.now(timezone.utc)
        book.set_keywords(keywords_list)

        db.session.add(book)
        db.session.commit()

        logger.info(f"Book saved/updated: {item_id}")
        return book

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error saving book {api_item.get('isbn')}: {str(e)}")
        return None
