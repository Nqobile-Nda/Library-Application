from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, User, Person, Book, Category, Borrow
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = "spiderman_123"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///names.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def index():
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return "Username already exists."
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('view_books'))
        else:
            return "Invalid credentials"
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/names')
def list_names():
    people = Person.query.all()
    return render_template('names.html', people=people)

@app.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_name(id):
    person = Person.query.get_or_404(id)
    db.session.delete(person)
    db.session.commit()
    return redirect(url_for('list_names'))

@app.route('/edit/<int:id>')
@login_required
def edit_name(id):
    person = Person.query.get_or_404(id)
    return render_template('edit.html', person=person)

@app.route('/update/<int:id>', methods=['POST'])
@login_required
def update_name(id):
    person = Person.query.get_or_404(id)
    person.name = request.form['name']
    db.session.commit()
    flash('Name updated!')
    return redirect(url_for('list_names'))

@app.route('/books')
@login_required
def view_books():
    search_query = request.args.get('search')
    filter_by = request.args.get('filter')
    books = Book.query

    if search_query:
        pattern = f"%{search_query}%"
        books = books.filter(db.or_(Book.title.ilike(pattern), Book.author.ilike(pattern)))

    if filter_by == 'available':
        books = books.filter(Book.quantity > 0)

    books = books.all()
    return render_template('books.html', books=books, search_query=search_query, filter_by=filter_by, now=datetime.utcnow())

@app.route('/books/add', methods=['GET', 'POST'])
@login_required
def add_book():
    categories = Category.query.all()
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        quantity = int(request.form['quantity'])
        category_id = request.form.get('category') or None
        new_book = Book(title=title, author=author, quantity=quantity, category_id=category_id)
        db.session.add(new_book)
        db.session.commit()
        flash('Book added!')
        return redirect(url_for('view_books'))
    return render_template('add_book.html', categories=categories)

@app.route('/books/edit/<int:book_id>', methods=['GET', 'POST'])
@login_required
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)
    categories = Category.query.all()
    if request.method == 'POST':
        book.title = request.form['title']
        book.author = request.form['author']
        book.quantity = int(request.form['quantity'])
        book.category_id = request.form.get('category') or None
        db.session.commit()
        flash('Book updated!')
        return redirect(url_for('view_books'))
    return render_template('edit_book.html', book=book, categories=categories)

@app.route('/books/delete/<int:book_id>', methods=['POST'])
@login_required
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    flash('Book deleted!')
    return redirect(url_for('view_books'))

@app.route('/categories/add', methods=['GET', 'POST'])
@login_required
def add_category():
    if request.method == 'POST':
        name = request.form['name'].strip()
        if not name:
            flash("Category name cannot be empty.")
            return redirect(url_for('add_category'))
        existing = Category.query.filter_by(name=name).first()
        if existing:
            flash("Category already exists!")
            return redirect(url_for('add_category'))
        new_cat = Category(name=name)
        db.session.add(new_cat)
        db.session.commit()
        flash("Category added!")
        return redirect(url_for('view_categories'))
    return render_template('add_category.html')

@app.route('/categories')
@login_required
def view_categories():
    categories = Category.query.all()
    return render_template('categories.html', categories=categories)

@app.route('/borrow/<int:book_id>')
@login_required
def borrow_book(book_id):
    book = Book.query.get_or_404(book_id)
    if book.quantity < 1:
        return "Book is out of stock", 400
    borrow = Borrow(user_id=current_user.id, book_id=book_id)
    db.session.add(borrow)
    book.quantity -= 1
    db.session.commit()
    return redirect(url_for('view_books'))

@app.route('/returns/<int:borrow_id>')
@login_required
def return_book(borrow_id):
    borrow = Borrow.query.get_or_404(borrow_id)
    if borrow.user_id != current_user.id:
        return "Unauthorized", 403
    borrow.return_date = datetime.utcnow()
    borrow.book.quantity += 1
    db.session.commit()
    flash("Book returned!")
    return redirect(url_for('view_books'))

@app.route('/my-borrows')
@login_required
def my_borrows():
    borrows = Borrow.query.filter_by(user_id=current_user.id).all()
    return render_template('my_borrows.html', borrows=borrows)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
