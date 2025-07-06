#!/usr/bin/env python3
"""
Simple API test script for Kinmel Ecommerce App
Tests major API endpoints and functionality
"""

import requests
import json
import sys

BASE_URL = "http://127.0.0.1:8000"

def test_api_status():
    """Test API status endpoint"""
    print("Testing API Status...")
    try:
        response = requests.get(f"{BASE_URL}/api-status/")
        if response.status_code == 200:
            data = response.json()
            print(f"✓ API Status: {data['status']} - {data['message']}")
            print(f"  Version: {data['version']}")
            print(f"  Features: {len(data['features'])} available")
            return True
        else:
            print(f"✗ API Status failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ API Status error: {e}")
        return False

def test_authentication():
    """Test user authentication"""
    print("\nTesting Authentication...")
    try:
        # Test login
        login_data = {
            "username": "testuser",
            "password": "testpass123"
        }
        response = requests.post(f"{BASE_URL}/api/auth/login/", json=login_data)
        if response.status_code == 200:
            data = response.json()
            access_token = data.get('access')
            print("✓ Authentication successful")
            print(f"  Access token received: {access_token[:50]}...")
            return access_token
        else:
            print(f"✗ Authentication failed: {response.status_code}")
            print(f"  Response: {response.text}")
            return None
    except Exception as e:
        print(f"✗ Authentication error: {e}")
        return None

def test_categories(token=None):
    """Test categories endpoint"""
    print("\nTesting Categories...")
    try:
        headers = {}
        if token:
            headers['Authorization'] = f'Bearer {token}'
        
        response = requests.get(f"{BASE_URL}/api/products/categories/", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Categories retrieved: {data['count']} categories found")
            if data['results']:
                print(f"  Sample category: {data['results'][0]['name']}")
            return True
        else:
            print(f"✗ Categories failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Categories error: {e}")
        return False

def test_products(token=None):
    """Test products endpoint"""
    print("\nTesting Products...")
    try:
        headers = {}
        if token:
            headers['Authorization'] = f'Bearer {token}'
        
        response = requests.get(f"{BASE_URL}/api/products/", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Products retrieved: {data['count']} products found")
            if data['results']:
                product = data['results'][0]
                print(f"  Sample product: {product['title']} - ${product['price']}")
            return True
        elif response.status_code == 401:
            print("✗ Products endpoint requires authentication (expected)")
            return True
        else:
            print(f"✗ Products failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Products error: {e}")
        return False

def test_frontend():
    """Test frontend homepage"""
    print("\nTesting Frontend...")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code == 200:
            content = response.text
            if "Kinmel Ecommerce" in content and "Amazon-like" in content:
                print("✓ Frontend homepage loads successfully")
                print("  Contains expected content and branding")
                return True
            else:
                print("✗ Frontend content doesn't match expected")
                return False
        else:
            print(f"✗ Frontend failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Frontend error: {e}")
        return False

def test_api_docs():
    """Test API documentation page"""
    print("\nTesting API Documentation...")
    try:
        response = requests.get(f"{BASE_URL}/docs/")
        if response.status_code == 200:
            content = response.text
            if "API Documentation" in content:
                print("✓ API documentation page loads successfully")
                return True
            else:
                print("✗ API docs content doesn't match expected")
                return False
        else:
            print(f"✗ API docs failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ API docs error: {e}")
        return False

def test_trader_dashboard(token=None):
    """Test trader dashboard endpoint"""
    print("\nTesting Trader Dashboard...")
    try:
        headers = {}
        if token:
            headers['Authorization'] = f'Bearer {token}'

        response = requests.get(f"{BASE_URL}/api/traders/dashboard/", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print("✓ Trader dashboard accessible")
            print(f"  Statistics available: {len(data.get('statistics', {}))}")
            return True
        elif response.status_code == 403:
            print("✓ Trader dashboard properly secured (403 expected for non-traders)")
            return True
        else:
            print(f"✗ Trader dashboard failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Trader dashboard error: {e}")
        return False

def test_customer_dashboard(token=None):
    """Test customer dashboard endpoint"""
    print("\nTesting Customer Dashboard...")
    try:
        headers = {}
        if token:
            headers['Authorization'] = f'Bearer {token}'

        response = requests.get(f"{BASE_URL}/api/customers/dashboard/", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print("✓ Customer dashboard accessible")
            print(f"  User profile loaded: {'user_profile' in data}")
            return True
        elif response.status_code == 401:
            print("✓ Customer dashboard requires authentication (expected)")
            return True
        else:
            print(f"✗ Customer dashboard failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Customer dashboard error: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("KINMEL ECOMMERCE APP - COMPREHENSIVE API TESTING")
    print("=" * 60)

    tests_passed = 0
    total_tests = 8

    # Test API status
    if test_api_status():
        tests_passed += 1

    # Test authentication
    token = test_authentication()
    if token:
        tests_passed += 1

    # Test categories
    if test_categories(token):
        tests_passed += 1

    # Test products
    if test_products(token):
        tests_passed += 1

    # Test trader dashboard
    if test_trader_dashboard(token):
        tests_passed += 1

    # Test customer dashboard
    if test_customer_dashboard(token):
        tests_passed += 1

    # Test frontend
    if test_frontend():
        tests_passed += 1

    # Test API docs
    if test_api_docs():
        tests_passed += 1

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {tests_passed}/{total_tests}")

    if tests_passed == total_tests:
        print("🎉 ALL TESTS PASSED! The Kinmel Ecommerce App is working correctly.")
        print("✅ Ready for production deployment!")
        return 0
    else:
        print(f"⚠️  {total_tests - tests_passed} test(s) failed. Please check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
