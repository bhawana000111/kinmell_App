#!/usr/bin/env python3
"""
Test customer dashboard endpoint to debug the 500 error
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_customer_dashboard():
    """Test customer dashboard with authentication"""
    print("Testing Customer Dashboard...")
    
    # First login to get a token
    login_data = {
        "username": "admin",
        "password": "admin123"
    }
    
    try:
        # Login
        login_response = requests.post(f"{BASE_URL}/api/auth/login/", json=login_data)
        if login_response.status_code != 200:
            print(f"Login failed: {login_response.status_code}")
            print(f"Response: {login_response.text}")
            return False
        
        token = login_response.json().get('access')
        if not token:
            print("No access token received")
            return False
        
        print(f"✓ Login successful, token: {token[:50]}...")
        
        # Test customer dashboard
        headers = {'Authorization': f'Bearer {token}'}
        dashboard_response = requests.get(f"{BASE_URL}/api/customers/dashboard/", headers=headers)
        
        print(f"Dashboard response status: {dashboard_response.status_code}")
        print(f"Dashboard response: {dashboard_response.text}")
        
        if dashboard_response.status_code == 200:
            data = dashboard_response.json()
            print("✓ Customer dashboard accessible")
            print(f"  User profile loaded: {'user_profile' in data}")
            return True
        else:
            print(f"✗ Customer dashboard failed: {dashboard_response.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

if __name__ == "__main__":
    test_customer_dashboard()
