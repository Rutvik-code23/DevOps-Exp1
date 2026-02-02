import os
from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime, timezone

app = Flask(__name__)

# In-memory "database" — just a list of dicts
# WARNING: Data disappears when the app restarts (normal on Render)
books = []

# For generating simple incremental IDs
next_id = 1

app.config['SECRET_KEY'] = os.environ.get(
    'SECRET_KEY',
    'dev-secret-key-change-me-for-production'
)


@app.template_filter('datetimeformat')
def datetimeformat(value, fmt='%Y'):
    """
    Simple Jinja filter used in templates as {{ 'now'|datetimeformat }}.
    - If the value is "now", return the current UTC year (or given format).
    - If the value is a datetime, format it using the provided format.
    - Otherwise, just return the value unchanged so the template still renders.
    """
    if isinstance(value, str) and value.lower() == 'now':
        # Use a timezone-aware UTC datetime to avoid deprecated datetime.utcnow()
        return datetime.now(timezone.utc).strftime(fmt)
    if hasattr(value, 'strftime'):
        return value.strftime(fmt)
    return value


@app.route('/')
def index():
    recent = sorted(books, key=lambda b: b['date_added'], reverse=True)[:5]
    stats = {
        'total': len(books),
        'finished': sum(1 for b in books if b['status'] == 'finished'),
        'reading': sum(1 for b in books if b['status'] == 'reading'),
        'want': sum(1 for b in books if b['status'] == 'want-to-read'),
    }
    return render_template('index.html', recent=recent, stats=stats)


@app.route('/add', methods=['GET', 'POST'])
def add_book():
    global next_id

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        author = request.form.get('author', '').strip()

        if not title or not author:
            flash('Title and author are required!', 'error')
            return redirect(url_for('add_book'))

        new_book = {
            'id': next_id,
            'title': title,
            'author': author,
            'year': request.form.get('year', type=int) or None,
            'pages': request.form.get('pages', type=int) or None,
            'status': request.form.get('status', 'want-to-read'),
            'rating': request.form.get('rating', type=int) or None,
            'date_added': datetime.utcnow(),
            'date_finished': None,
        }

        books.append(new_book)
        next_id += 1

        flash('Book added successfully!', 'success')
        return redirect(url_for('list_books'))

    return render_template('add.html')


@app.route('/books')
def list_books():
    status_filter = request.args.get('status', 'all')

    filtered_books = books
    if status_filter != 'all':
        filtered_books = [b for b in books if b['status'] == status_filter]

    sorted_books = sorted(filtered_books, key=lambda b: b['date_added'], reverse=True)
    return render_template('list.html', books=sorted_books, status_filter=status_filter)


@app.route('/book/<int:book_id>')
def book_detail(book_id):
    book = next((b for b in books if b['id'] == book_id), None)
    if book is None:
        flash('Book not found!', 'error')
        return redirect(url_for('list_books'))
    return render_template('book_detail.html', book=book)


@app.route('/stats')
def stats():
    by_status = {'want-to-read': 0, 'reading': 0, 'finished': 0}
    total_pages = 0
    total_rating = 0
    finished_count = 0

    for b in books:
        by_status[b['status']] += 1
        if b['pages']:
            total_pages += b['pages']
        if b['status'] == 'finished' and b['rating']:
            total_rating += b['rating']
            finished_count += 1

    avg_rating = round(total_rating / finished_count, 1) if finished_count > 0 else 0

    return render_template('stats.html',
                           by_status=by_status,
                           total_books=len(books),
                           total_pages=total_pages,
                           avg_rating=avg_rating,
                           finished_count=finished_count)


if __name__ == '__main__':
    # For local development
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=True)