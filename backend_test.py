import requests
import sys
import json
from datetime import datetime

class QuickBasketAPITester:
    def __init__(self, base_url="https://quickbasket-4.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_id = "session_test123"
        self.tests_run = 0
        self.tests_passed = 0
        self.product_ids = []
        self.cart_item_ids = []

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, list) and len(response_data) > 0:
                        print(f"   Response: Found {len(response_data)} items")
                    elif isinstance(response_data, dict):
                        print(f"   Response keys: {list(response_data.keys())}")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        success, response = self.run_test(
            "Root API Endpoint",
            "GET",
            "",
            200
        )
        return success

    def test_get_products(self):
        """Test getting all products"""
        success, response = self.run_test(
            "Get All Products",
            "GET",
            "products",
            200
        )
        if success and isinstance(response, list):
            self.product_ids = [product['id'] for product in response]
            print(f"   Found {len(response)} products")
            # Verify we have the expected 8 products
            expected_products = ["Fresh Bananas", "Mixed Vegetables", "Fresh Apples", 
                               "Orange Selection", "Premium Meat Selection", "Fresh Lettuce", 
                               "Milk - Whole", "Grocery Essentials"]
            found_products = [product['name'] for product in response]
            print(f"   Product names: {found_products}")
            
            if len(response) == 8:
                print("✅ Correct number of products found")
            else:
                print(f"❌ Expected 8 products, found {len(response)}")
        return success

    def test_get_categories(self):
        """Test getting categories"""
        success, response = self.run_test(
            "Get Categories",
            "GET",
            "categories",
            200
        )
        if success and 'categories' in response:
            categories = response['categories']
            print(f"   Categories: {categories}")
            expected_categories = ["Fruits", "Vegetables", "Meat", "Dairy", "Pantry"]
            if len(categories) == 5:
                print("✅ Correct number of categories found")
            else:
                print(f"❌ Expected 5 categories, found {len(categories)}")
        return success

    def test_get_products_by_category(self):
        """Test filtering products by category"""
        success, response = self.run_test(
            "Get Products by Category (Fruits)",
            "GET",
            "products",
            200,
            params={"category": "Fruits"}
        )
        if success and isinstance(response, list):
            fruit_products = [product['name'] for product in response if product['category'] == 'Fruits']
            print(f"   Fruit products: {fruit_products}")
            if len(fruit_products) > 0:
                print("✅ Found fruit products")
            else:
                print("❌ No fruit products found")
        return success

    def test_get_single_product(self):
        """Test getting a single product by ID"""
        if not self.product_ids:
            print("❌ No product IDs available for testing")
            return False
            
        product_id = self.product_ids[0]
        success, response = self.run_test(
            "Get Single Product",
            "GET",
            f"products/{product_id}",
            200
        )
        if success and 'name' in response:
            print(f"   Product: {response['name']} - ${response['price']}")
        return success

    def test_add_to_cart(self):
        """Test adding items to cart"""
        if not self.product_ids:
            print("❌ No product IDs available for testing")
            return False
            
        product_id = self.product_ids[0]
        success, response = self.run_test(
            "Add Item to Cart",
            "POST",
            "cart/items",
            200,
            data={
                "productId": product_id,
                "quantity": 2,
                "sessionId": self.session_id
            }
        )
        if success and 'id' in response:
            self.cart_item_ids.append(response['id'])
            print(f"   Added cart item with ID: {response['id']}")
        return success

    def test_get_cart(self):
        """Test getting cart contents"""
        success, response = self.run_test(
            "Get Cart Contents",
            "GET",
            f"cart/{self.session_id}",
            200
        )
        if success and 'items' in response:
            items = response['items']
            print(f"   Cart has {len(items)} items")
            for item in items:
                if 'product' in item:
                    print(f"   - {item['product']['name']} x{item['quantity']}")
        return success

    def test_update_cart_item(self):
        """Test updating cart item quantity"""
        if not self.cart_item_ids:
            print("❌ No cart item IDs available for testing")
            return False
            
        item_id = self.cart_item_ids[0]
        success, response = self.run_test(
            "Update Cart Item Quantity",
            "PUT",
            f"cart/items/{item_id}",
            200,
            data={"quantity": 3}
        )
        if success and 'quantity' in response:
            print(f"   Updated quantity to: {response['quantity']}")
        return success

    def test_create_order(self):
        """Test creating an order"""
        success, response = self.run_test(
            "Create Order",
            "POST",
            "orders",
            200,
            data={
                "sessionId": self.session_id,
                "customerInfo": {
                    "name": "Test Customer",
                    "email": "test@example.com",
                    "phone": "123-456-7890",
                    "address": "123 Test Street, Test City"
                }
            }
        )
        if success and 'id' in response:
            print(f"   Order created with ID: {response['id']}")
            print(f"   Total amount: ${response.get('totalAmount', 0)}")
            print(f"   Status: {response.get('status', 'unknown')}")
        return success

    def test_remove_cart_item(self):
        """Test removing item from cart"""
        if not self.cart_item_ids:
            print("❌ No cart item IDs available for testing")
            return False
            
        item_id = self.cart_item_ids[0]
        success, response = self.run_test(
            "Remove Cart Item",
            "DELETE",
            f"cart/items/{item_id}",
            200
        )
        if success and 'message' in response:
            print(f"   {response['message']}")
        return success

    def test_clear_cart(self):
        """Test clearing entire cart"""
        success, response = self.run_test(
            "Clear Cart",
            "DELETE",
            f"cart/{self.session_id}",
            200
        )
        if success and 'message' in response:
            print(f"   {response['message']}")
        return success

def main():
    print("🛒 QuickBasket API Testing Suite")
    print("=" * 50)
    
    tester = QuickBasketAPITester()
    
    # Test sequence
    tests = [
        tester.test_root_endpoint,
        tester.test_get_products,
        tester.test_get_categories,
        tester.test_get_products_by_category,
        tester.test_get_single_product,
        tester.test_add_to_cart,
        tester.test_get_cart,
        tester.test_update_cart_item,
        tester.test_create_order,
        # Note: Order creation clears cart, so we need to add items again for removal tests
        tester.test_add_to_cart,  # Add item again
        tester.test_remove_cart_item,
        tester.test_clear_cart
    ]
    
    print(f"\n🚀 Running {len(tests)} API tests...")
    
    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
            tester.tests_run += 1
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed! Backend API is working correctly.")
        return 0
    else:
        failed_tests = tester.tests_run - tester.tests_passed
        print(f"⚠️  {failed_tests} test(s) failed. Please check the backend implementation.")
        return 1

if __name__ == "__main__":
    sys.exit(main())