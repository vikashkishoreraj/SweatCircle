from flask import Flask, flash, redirect, render_template, session, url_for
from flask_bootstrap import Bootstrap5
from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email
from database_func import *


app = Flask(__name__)
app.config['SECRET_KEY'] = 'bobob'

bootstrap = Bootstrap5(app)

class LoginForm(FlaskForm):
    email = EmailField('Email Address', validators=[DataRequired(), Email()], render_kw={'placeholder': 'name@example.com'},)
    password = PasswordField('Password', validators=[DataRequired()], render_kw={'placeholder': 'Enter your password'},)
    submit = SubmitField('Sign In')

class RegisterForm(FlaskForm):
    email = EmailField('Email Address', validators=[DataRequired(), Email()], render_kw={'placeholder': 'name@example.com'},)
    password = PasswordField('Password', validators=[DataRequired()], render_kw={'placeholder': 'Enter your password'},)
    submit = SubmitField('Create Account')


@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data

        if verify_login(email, password):
            session['user'] = email
            flash('Logged in successfully!', 'success')
            return redirect(url_for('login'))
        else:
            flash('Invalid email or password. Please try again.', 'danger')

    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data
        register_user(email, password)
        session['user'] = email
        flash('Account created successfully!', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)