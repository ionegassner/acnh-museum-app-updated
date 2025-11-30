import os
import google.generativeai as genai
from flask import Blueprint, request, jsonify

gemini_bp = Blueprint('gemini_bp', __name__)

try:
    GOOGLE_API_KEY = os.environ['GOOGLE_API_KEY']
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel('gemini-pro')
except KeyError:
    model = None
    print("GOOGLE_API_KEY environment variable not set. Gemini functionality will be disabled.")

@gemini_bp.route('/how-to-find', methods=['POST'])
def how_to_find():
    if not model:
        return jsonify({'error': 'Gemini API not configured'}), 500

    item_name = request.json.get('item_name')
    prompt = f"In Animal Crossing: New Horizons, how do you find {item_name}? Keep the answer to a few sentences."
    response = model.generate_content(prompt)
    return jsonify({'text': response.text})