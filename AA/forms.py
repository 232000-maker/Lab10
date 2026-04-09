from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField, FileRequired
from wtforms import PasswordField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp


class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[
        DataRequired(), 
        Length(min=2, max=20), 
        Regexp('^[A-Za-z0-9_]+$', message="Username must contain only letters, numbers, or underscores.")
    ])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(), 
        EqualTo('password', message="Passwords must match.")
    ])
    submit = SubmitField('Sign Up')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class ContactForm(FlaskForm):
    phone = StringField('Phone Number', validators=[
        DataRequired(),
        Regexp('^\\+?[0-9]{10,15}$', message="Invalid phone number format.")
    ])
    address = StringField('Address', validators=[DataRequired(), Length(max=200)])
    city = StringField('City', validators=[DataRequired(), Length(max=50)])
    submit = SubmitField('Update Contact Details')

class TodoForm(FlaskForm):
    title = StringField('Todo Title', validators=[DataRequired(), Length(max=200)])
    desc = TextAreaField('Todo Description', validators=[DataRequired(), Length(max=500)])
    submit = SubmitField('Submit')

class UploadForm(FlaskForm):
    file = FileField('Select File', validators=[
        FileRequired(),
        FileAllowed(['png', 'jpg', 'jpeg', 'gif'], 'Images only!')
    ])
    submit = SubmitField('Upload')
