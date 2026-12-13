from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_bootstrap import Bootstrap5
from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, SubmitField, StringField
from wtforms.validators import DataRequired, Email
from database_func import *
from functools import wraps


app = Flask(__name__)
app.config['SECRET_KEY'] = 'bobob'

bootstrap = Bootstrap5(app)

class LoginForm(FlaskForm):
    user_name = StringField('User name', validators=[DataRequired()], render_kw={'placeholder': 'bob'},)
    password = PasswordField('Password', validators=[DataRequired()], render_kw={'placeholder': 'Enter your password'},)
    submit = SubmitField('Sign In')

class RegisterForm(FlaskForm):
    user_name = StringField('User name', validators=[DataRequired()], render_kw={'placeholder': 'bob'},)
    password = PasswordField('Password', validators=[DataRequired()], render_kw={'placeholder': 'Enter your password'},)
    submit = SubmitField('Create Account')

class CreateCircleForm(FlaskForm):
    circle_name = StringField("Circle name", validators=[DataRequired()], render_kw={"placeholder": "GOATS"},)
    submit = SubmitField("Create Circle")

class AddMemberForm(FlaskForm):
    username = StringField(
        "Username to add",
        validators=[DataRequired()],
        render_kw={"placeholder": "bob"},
    )
    submit = SubmitField("Add to Circle")

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user_name = form.user_name.data.strip()
        password = form.password.data
        user_id = verify_login(user_name, password)
        if user_id is not None:
            session["user_id"] = user_id
            session["user_name"] = user_name
            flash("Logged in successfully!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid user name or password. Please try again.", "danger")
    return render_template("login.html", form=form)


@app.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        user_name = form.user_name.data.strip()
        password = form.password.data
        user_id = register_user(user_name, password)
        if user_id is None:
            flash("That username is already taken.", "danger")
            return render_template("register.html", form=form)
        session["user_id"] = user_id
        session["user_name"] = user_name
        flash("Account created successfully!", "success")
        return redirect(url_for("dashboard"))
    return render_template("register.html", form=form)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    circles = get_user_circles(user_id)
    create_form = CreateCircleForm()

    selected_circle = None
    members = []
    requested_id = request.args.get("circle_id", type=int)

    if circles:
        selected_circle = next(
            (c for c in circles if c["id"] == requested_id), circles[0]
        )
        members = get_circle_members(selected_circle["id"])

    return render_template(
        "dashboard.html",
        user_name=session.get("user_name"),
        circles=circles,
        selected_circle=selected_circle,
        members=members,
        create_form=create_form,
        add_member_form=AddMemberForm(),
    )


@app.route("/circles/create", methods=["POST"])
@login_required
def create_circle_route():
    form = CreateCircleForm()
    if form.validate_on_submit():
        circle_name = form.circle_name.data.strip()
        circle_id = create_circle(circle_name, session["user_id"])
        if circle_id is None:
            flash("A circle with that name already exists.", "danger")
            return redirect(url_for("dashboard"))
        flash(f"Circle '{circle_name}' created!", "success")
        return redirect(url_for("dashboard", circle_id=circle_id))

    flash("Please enter a valid circle name.", "danger")
    return redirect(url_for("dashboard"))

@app.route("/circles/<int:circle_id>/members/add", methods=["POST"])
@login_required
def add_circle_member_route(circle_id: int):
    form = AddMemberForm()
    if not form.validate_on_submit():
        flash("Please enter a valid username.", "danger")
        return redirect(url_for("dashboard", circle_id=circle_id))

    user_circles = get_user_circles(session["user_id"])
    target_circle = next((c for c in user_circles if c["id"] == circle_id), None)

    if target_circle is None or target_circle["role"] != "owner":
        flash("Only the circle owner can add members to this circle.", "danger")
        return redirect(url_for("dashboard", circle_id=circle_id))

    target_username = form.username.data.strip()
    target_user_id = get_user_by_username(target_username)
    if target_user_id is None:
        flash(f"No user found with username '{target_username}'.", "danger")
        return redirect(url_for("dashboard", circle_id=circle_id))

    added = add_user_to_circle(circle_id, target_user_id, role="member")
    if not added:
        flash(f"'{target_username}' is already in '{target_circle['name']}'.", "warning")
    else:
        flash(f"Added '{target_username}' to '{target_circle['name']}'!", "success")

    return redirect(url_for("dashboard", circle_id=circle_id))
if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)