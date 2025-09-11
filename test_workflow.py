#!/usr/bin/env python3
"""
Test script for the Customer Support Orchestrator workflow.
Tests different types of queries to validate routing and responses.
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_query(query, customer_id, expected_status=None):
    """Test a single query and return the response."""
    payload = {
        "query": query,
        "customer_id": customer_id
    }
    
    try:
        response = requests.post(f"{BASE_URL}/query", json=payload)
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Query: '{query}'")
            print(f"   Status: {result['status']}")
            print(f"   Response: {result['response']}")
            if expected_status and result['status'] != expected_status:
                print(f"   ⚠️  Expected status: {expected_status}")
            print()
            return result
        else:
            print(f"❌ Query: '{query}' - HTTP {response.status_code}")
            print(f"   Error: {response.text}")
            print()
            return None
    except Exception as e:
        print(f"❌ Query: '{query}' - Exception: {e}")
        print()
        return None

def main():
    """Run comprehensive tests."""
    print("🧪 Testing Customer Support Orchestrator Workflow")
    print("=" * 50)
    
    # Test FAQ queries
    print("📚 Testing FAQ Queries:")
    test_query("What is your return policy?", "123", "resolved")
    test_query("How long does shipping take?", "456", "resolved")
    test_query("How do I reset my password?", "789", "resolved")
    
    # Test database queries
    print("💾 Testing Database Queries:")
    test_query("What is my account balance?", "123", "resolved")
    test_query("When was my last login?", "456", "resolved")
    test_query("What subscription do I have?", "123", "resolved")
    
    # Test escalation queries
    print("🚨 Testing Escalation Queries:")
    test_query("My order is completely wrong and I'm very angry", "123", "escalated")
    test_query("I need to speak to a manager immediately", "456", "escalated")
    test_query("This is a complex technical issue that needs human help", "789", "escalated")
    
    # Test edge cases
    print("🔍 Testing Edge Cases:")
    test_query("", "123")  # Empty query
    test_query("This is a very long query that might cause issues with the system and should be handled properly", "456")
    
    print("✅ Testing completed!")

if __name__ == "__main__":
    main()
