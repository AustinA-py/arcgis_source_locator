from flask import Flask, render_template, request, jsonify, session, redirect
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired
import os
from services.agol_service import AGOLService
from utils.logger import setup_logger

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-here')

logger = setup_logger(__name__)

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    portal_url = StringField('Portal URL', default='https://www.arcgis.com')
    submit = SubmitField('Connect')

@app.route('/')
def index():
    form = LoginForm()
    return render_template('index.html', form=form)

@app.route('/connect', methods=['POST'])
def connect():
    form = LoginForm()
    if form.validate_on_submit():
        try:
            agol_service = AGOLService(
                username=form.username.data,
                password=form.password.data,
                portal_url=form.portal_url.data
            )
            
            # Store service info in session (in production, use more secure storage)
            session['connected'] = True
            session['username'] = form.username.data
            session['portal_url'] = form.portal_url.data
            session['password'] = form.password.data  # In production, handle more securely
            
            return jsonify({'success': True, 'message': 'Connected successfully'})
        except Exception as e:
            logger.error(f"Connection failed: {str(e)}")
            return jsonify({'success': False, 'error': str(e)})
    
    return jsonify({'success': False, 'error': 'Form validation failed'})

@app.route('/feature-layers', methods=['POST'])
def get_feature_layers():
    if not session.get('connected'):
        return jsonify({'error': 'Not connected to AGOL'}), 401
    
    try:
        # Get filter parameters from the request
        filters = request.get_json() or {}
        
        agol_service = AGOLService(
            username=session.get('username'),
            password=session.get('password'),
            portal_url=session.get('portal_url')
        )
        
        layers_data = agol_service.get_all_feature_layers_with_services(filters)
        return jsonify(layers_data)
    
    except Exception as e:
        logger.error(f"Error fetching feature layers: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/dashboard')
def dashboard():
    if not session.get('connected'):
        return redirect('/')
    
    username = session.get('username', 'User')
    return render_template('dashboard.html', username=username)

@app.route('/owners')
def get_owners():
    if not session.get('connected'):
        return jsonify({'error': 'Not connected to AGOL'}), 401
    
    try:
        agol_service = AGOLService(
            username=session.get('username'),
            password=session.get('password'),
            portal_url=session.get('portal_url')
        )
        
        owners = agol_service.get_available_owners()
        return jsonify({'owners': owners})
    
    except Exception as e:
        logger.error(f"Error fetching owners: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/tags')
def get_tags():
    if not session.get('connected'):
        return jsonify({'error': 'Not connected to AGOL'}), 401
    
    try:
        agol_service = AGOLService(
            username=session.get('username'),
            password=session.get('password'),
            portal_url=session.get('portal_url')
        )
        
        tags = agol_service.get_common_tags()
        return jsonify({'tags': tags})
    
    except Exception as e:
        logger.error(f"Error fetching tags: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/consuming-applications', methods=['POST'])
def get_consuming_applications():
    if not session.get('connected'):
        return jsonify({'error': 'Not connected to AGOL'}), 401
    
    try:
        data = request.get_json()
        layer_url = data.get('layer_url')
        app_type = data.get('app_type')
        
        if not layer_url or not app_type:
            return jsonify({'error': 'Missing layer_url or app_type'}), 400
        
        agol_service = AGOLService(
            username=session.get('username'),
            password=session.get('password'),
            portal_url=session.get('portal_url')
        )
        
        result = agol_service.find_consuming_applications(layer_url, app_type)
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error finding consuming applications: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)