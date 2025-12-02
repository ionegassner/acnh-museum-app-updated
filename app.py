from unicodedata import name
from webbrowser import get
from flask import Flask, render_template, request, jsonify, json, g, session, flash, redirect
import urllib.request
from flask_sqlalchemy import SQLAlchemy
from models import User, Fish, UserFish, Fossil, UserFossil, UserBug, Bug, SeaCreature, UserSeaCreature, connect_db, db
import requests, random
from forms import RegisterForm, LoginForm
from sqlalchemy import exc
from gemini import gemini_bp

app = Flask(__name__)
app.register_blueprint(gemini_bp, url_prefix='/gemini')

app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://postgres:password@localhost:5432/acnh"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ECHO"] = True
app.config["SECRET_KEY"] = "secretpwdddd"

connect_db(app)

CURR_USER_KEY = "curr_user"


API_BASE_URL = "https://api.nookipedia.com/"
API_KEY = "785abf0c-6c4b-40ac-8f3b-58d37edeb9b8" 
ITEMS = ["fish", "sea", "bugs", "fossils"]


NOOKIPEDIA_ENDPOINTS = {
    "fish": "nh/fish",
    "sea": "nh/sea",
    "bugs": "nh/bugs",
    "fossils": "nh/fossils/all"
}

def get_all_items_by_type(type):
    endpoint = f"{API_BASE_URL}{NOOKIPEDIA_ENDPOINTS[type]}"
    headers = {
        "X-API-KEY": API_KEY,
        "Accept-Version": "1.0.0"
    }
    response = requests.get(endpoint, headers=headers)
    response.raise_for_status()
    return response.json()


@app.before_request
def add_user_to_g():
    """If we're logged in, add curr user to Flask global."""

    if CURR_USER_KEY in session:
        g.user = User.query.get(session[CURR_USER_KEY])

    else:
        g.user = None

def do_login(user):
    """Log in user."""

    session[CURR_USER_KEY] = user.id

def do_logout():
    """Logout user."""

    if CURR_USER_KEY in session:
        del session[CURR_USER_KEY]


@app.route("/signup", methods=["GET", "POST"])
def signup():
    """Handle user signup"""
    
    form = RegisterForm()

    if form.validate_on_submit():
        try:
            user = User.register(
                username=form.username.data,
                password=form.password.data)
            db.session.commit()

        except exc.IntegrityError:
            flash("Username already taken", 'danger')
            return render_template('/signup.html', form=form)

        do_login(user)
        return redirect("/")

    else:
        return render_template('users/signup.html', form=form)

@app.route('/login', methods=["GET", "POST"])
def login():
    """Handle user login."""

    form = LoginForm()

    if form.validate_on_submit():
        user = User.authenticate(form.username.data,
                                 form.password.data)

        if user:
            do_login(user)
            flash(f"Hello, {user.username}!", "success")
            return redirect("/")

        flash("Invalid credentials.", 'danger')

    return render_template('users/login.html', form=form)

@app.route('/logout')
def logout():
    """Handle logout of user."""

    do_logout()
    flash("You have successfully logged out!", "success")
    
    return redirect("/login")



@app.route("/", methods=["GET"])
def root():
    """Redirect to homepage"""
    return redirect("/index")

@app.route("/index")
def index():
    """Homepage w/urls to items"""
    
    # Get a random item from each category that has a valid image URL
    random_fish = Fish.query.filter(Fish.img_url != '').order_by(db.func.random()).first()
    random_fossil = Fossil.query.filter(Fossil.img_url != '').order_by(db.func.random()).first()
    random_bug = Bug.query.filter(Bug.img_url != '').order_by(db.func.random()).first()
    random_sea_creature = SeaCreature.query.filter(SeaCreature.img_url != '').order_by(db.func.random()).first()

    image_urls = {
        "fish": random_fish.img_url if random_fish else "",
        "fossil": random_fossil.img_url if random_fossil else "",
        "bug": random_bug.img_url if random_bug else "",
        "sea_creature": random_sea_creature.img_url if random_sea_creature else ""
    }
    return render_template("home.html", images=image_urls)

@app.route("/items/add_form", methods=["GET"])
def show_add_item_form():
    if not g.user:
        flash("Access unauthorized.", "danger")
        return redirect("/")

    cats = {"empty" : "",
            "fish":"Fish",
            "sea_creature": "Sea Creature", 
            "fossil": "Fossil", 
            "bug": "Bug"}

    user = User.query.get_or_404(g.user.id)

    # Get IDs of items the user already has
    user_fish_ids = {f.id for f in user.fishes}
    user_bug_ids = {b.id for b in user.bugs}
    user_fossil_ids = {f.id for f in user.fossils}
    user_seacreature_ids = {s.id for s in user.sea_creatures}

    # Get items the user does NOT have
    fish = Fish.query.filter(Fish.id.notin_(user_fish_ids)).order_by(Fish.name).all()
    sea_creature = SeaCreature.query.filter(SeaCreature.id.notin_(user_seacreature_ids)).order_by(SeaCreature.name).all()
    fossil = Fossil.query.filter(Fossil.id.notin_(user_fossil_ids)).order_by(Fossil.name).all()
    bug = Bug.query.filter(Bug.id.notin_(user_bug_ids)).order_by(Bug.name).all()

    return render_template("users/input_form.html", user=user, cats=cats, fish=fish, sea_creature=sea_creature, fossil=fossil, bug=bug)

@app.route("/users/<int:user_id>/items", methods=["GET", "POST"])
def list_users_items(user_id):
    if user_id != g.user.id:
        flash("Access unauthorized.", "danger")
        return redirect("/index")

    user = User.query.get_or_404(user_id)

    if request.form.get('cat_name', None) is not None:
        if request.form['cat_name'] == "fish":
            db_fish = Fish.query.filter(Fish.name==request.form["fish_name"]).one()

            if db_fish not in user.fishes:
                new_fish = UserFish(user_id=user.id, fish_id=db_fish.id)
                db.session.add(new_fish)
            else:
                flash(f"{db_fish.name} is already in your collection.", "warning")

        if request.form['cat_name'] == "fossil":
            db_fossil = Fossil.query.filter(Fossil.name==request.form["fossil_name"]).one()

            if db_fossil not in user.fossils:
                new_fossil = UserFossil(user_id=user.id, fossil_id=db_fossil.id)
                db.session.add(new_fossil)
            else:
                flash(f"{db_fossil.name} is already in your collection.", "warning")

        if request.form['cat_name'] == "bug":
            db_bug = Bug.query.filter(Bug.name==request.form["bug_name"]).one()

            if db_bug not in user.bugs:
                new_bug = UserBug(user_id=user.id, bug_id=db_bug.id)
                db.session.add(new_bug)
            else:
                flash(f"{db_bug.name} is already in your collection.", "warning")

        if request.form['cat_name'] == "sea_creature":
            db_seacreature = SeaCreature.query.filter(SeaCreature.name==request.form["sea_creature_name"]).one()

            if db_seacreature not in user.sea_creatures:
                new_seacreature = UserSeaCreature(user_id=user.id, screature_id=db_seacreature.id)
                db.session.add(new_seacreature)
            else:
                flash(f"{db_seacreature.name} is already in your collection.", "warning")

        db.session.commit()
        if request.form['cat_name'] != "empty":
            flash("Item added!", "success")
        return redirect("/items/add_form")

    users_fish = (
        Fish.query.join(User, Fish.users).filter(User.id==user_id).all()
    )
    users_bug = (
        Bug.query.join(User, Bug.users).filter(User.id==user_id).all()
    )
    users_seacreature = (
        SeaCreature.query.join(User, SeaCreature.users).filter(User.id==user_id).all()
    )
    users_fossil = (
        Fossil.query.join(User, Fossil.users).filter(User.id==user_id).all()
    )
    
    return render_template("users/items.html", user=user, users_fish=users_fish, users_bug=users_bug, users_fossil=users_fossil, users_seacreature=users_seacreature, fish_total=Fish.query.count(), fossil_total=Fossil.query.count(), sea_total=SeaCreature.query.count(), bug_total=Bug.query.count())


@app.route("/items/delete", methods=["POST"])
def delete_item():
    """Delete an item from a user's collection."""
    if not g.user:
        flash("Access unauthorized.", "danger")
        return redirect("/login")

    item_type = request.form.get("item_type")
    item_id = request.form.get("item_id")
    user_id = g.user.id

    if item_type == "fish":
        UserFish.query.filter_by(user_id=user_id, fish_id=item_id).delete()
    elif item_type == "bug":
        UserBug.query.filter_by(user_id=user_id, bug_id=item_id).delete()
    elif item_type == "sea_creature":
        UserSeaCreature.query.filter_by(user_id=user_id, screature_id=item_id).delete()
    elif item_type == "fossil":
        UserFossil.query.filter_by(user_id=user_id, fossil_id=item_id).delete()
    else:
        flash("Invalid item type.", "danger")
        return redirect(f"/users/{user_id}/items")

    db.session.commit()
    flash("Item removed from your collection!", "success")
    return redirect(f"/users/{user_id}/items")

@app.route("/items/add", methods=["POST"])
def add_item():
    """Add an item to a user's collection from a category page."""
    if not g.user:
        flash("Access unauthorized.", "danger")
        return redirect("/login")

    item_type = request.form.get("item_type")
    item_id = request.form.get("item_id")
    user = g.user

    if item_type == "fish":
        item = Fish.query.get(item_id)
        if item and item not in user.fishes:
            user.fishes.append(item)
            flash(f"{item.name} added to your collection!", "success")
        elif item in user.fishes:
            flash(f"{item.name} is already in your collection.", "warning")

    elif item_type == "bug":
        item = Bug.query.get(item_id)
        if item and item not in user.bugs:
            user.bugs.append(item)
            flash(f"{item.name} added to your collection!", "success")
        elif item in user.bugs:
            flash(f"{item.name} is already in your collection.", "warning")

    elif item_type == "sea_creature":
        item = SeaCreature.query.get(item_id)
        if item and item not in user.sea_creatures:
            user.sea_creatures.append(item)
            flash(f"{item.name} added to your collection!", "success")
        elif item in user.sea_creatures:
            flash(f"{item.name} is already in your collection.", "warning")

    elif item_type == "fossil":
        item = Fossil.query.get(item_id)
        if item and item not in user.fossils:
            user.fossils.append(item)
            flash(f"{item.name} added to your collection!", "success")
        elif item in user.fossils:
            flash(f"{item.name} is already in your collection.", "warning")
    else:
        flash("Invalid item type.", "danger")

    db.session.commit()
    # Redirect back to the page the user was on
    return redirect(request.referrer or f"/users/{g.user.id}/items")

@app.route("/fishes")
def get_fishes_list():
    """Show all fishes"""
    fishes = Fish.query.all()
    user_fish_ids = {f.id for f in g.user.fishes} if g.user else set()
    return render_template("cats/fishes.html", fishes=fishes, user_fish_ids=user_fish_ids)

@app.route("/fossils")
def get_fossils_list():
    """Show all fossils"""
    fossils = Fossil.query.all()
    user_fossil_ids = {f.id for f in g.user.fossils} if g.user else set()
    return render_template("cats/fossils.html", fossils=fossils, user_fossil_ids=user_fossil_ids)

@app.route("/bugs")
def get_bugs_list():
    """Show all bugs"""
    bugs = Bug.query.all()
    user_bug_ids = {b.id for b in g.user.bugs} if g.user else set()
    return render_template("cats/bugs.html", bugs=bugs, user_bug_ids=user_bug_ids)
    
@app.route("/sea_creatures")
def get_screatures_list():
    """Show all sea creatures"""
    sea_creatures = SeaCreature.query.all()
    user_seacreature_ids = {s.id for s in g.user.sea_creatures} if g.user else set()
    return render_template("cats/sea_creatures.html", sea_creatures=sea_creatures, user_seacreature_ids=user_seacreature_ids)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

        # Check if the DB is empty and populate it if needed.
        if not Fish.query.first():
            print("Database is empty. Populating with data from Nookipedia...")
            for cats in ITEMS:
                resp = get_all_items_by_type(cats)
                if cats == "fish":
                    for item in resp:
                        fish_data = Fish(name=item.get("name", ""), catch_phrase=item.get("catchphrase", ""), img_url=item.get("image_url", ""))
                        db.session.add(fish_data)
                elif cats == "sea":
                    for item in resp:
                        sea_data = SeaCreature(name=item.get("name", ""), catch_phrase=item.get("catchphrase", ""), img_url=item.get("image_url", ""))
                        db.session.add(sea_data)
                elif cats == "fossils":
                    for item in resp:
                        img_url = ""
                        if item.get("fossils") and len(item["fossils"]) > 0:
                            img_url = item["fossils"][0].get("image_url", "")
                        fossil_data = Fossil(name=item.get("name", ""), img_url=img_url)
                        db.session.add(fossil_data)
                elif cats == "bugs":
                    for item in resp:
                        bug_data = Bug(name=item.get("name", ""), catch_phrase=item.get("catchphrase", ""), img_url=item.get("image_url", ""))
                        db.session.add(bug_data)
                
                # Commit after each category
                db.session.commit()
            print("Database population complete.")

    app.run()