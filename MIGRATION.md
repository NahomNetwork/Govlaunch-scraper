# Migration Guide - New Async Implementation

## What Changed

### 1. **Single Query Instead of Separate Detail Calls**
   - **Before**: The scraper made two API calls per product:
     1. `SearchProducts` query to get a list of products
     2. `ProductPage` query for each product to get full details
   
   - **After**: Single `SearchProducts` query fetches all product details at once
     - Added all fields directly to the items in the SearchProducts query
     - Eliminated the need for `get_product_details()` function
     - Much faster and more efficient

### 2. **Class-Based Architecture**
   - **Before**: Script used standalone functions and global variables
   
   - **After**: Object-oriented design with `GovLaunchScraper` class
     - Encapsulates all functionality
     - Better code organization
     - Easier to maintain and extend
     - Configuration is instance-based

### 3. **Async/Await with httpx**
   - **Before**: Synchronous requests with `requests` library
   
   - **After**: Asynchronous with `httpx` and `asyncio`
     - Non-blocking I/O operations
     - Concurrent image downloads
     - Better performance for network operations
     - More scalable

## Key Benefits

1. **Performance**: Async operations allow concurrent image downloads
2. **Efficiency**: Single API query instead of N+1 queries (one list + N details)
3. **Maintainability**: Clean class-based structure
4. **Modern**: Uses Python 3.12+ async features

## Code Comparison

### Old Approach
```python
# Global configuration
API_URL = "..."
HEADERS = {...}

def get_all_products():
    # Returns basic product info
    return products

def get_product_details(slug):
    # Separate API call for each product
    return detailed_product

def process_product(product_summary):
    # Fetch details first
    product = get_product_details(slug)
    # Then process...
```

### New Approach
```python
class GovLaunchScraper:
    API_URL = "..."
    HEADERS = {...}
    
    async def get_all_products(self, client):
        # Returns FULL product details in one query
        # No separate detail calls needed
        return products_with_all_details
    
    async def process_product(self, client, product):
        # Product already has all details
        # Just download images
        return processed_data
```

## GraphQL Query Enhancement

### Before
```graphql
items {
    _id
    slug
    name
    logo
    description
    tags { ... }
}
```

### After
```graphql
items {
    _id
    slug
    name
    description
    about           # ← Added
    logo
    screenshots     # ← Added
    link           # ← Added
    socialMedia {   # ← Added
        linkedin
    }
    tags { ... }
    company {       # ← Added entire company object
        _id
        name
        slug
        logo
        description
        site
        socialMedia {
            linkedin
        }
    }
}
```

## Running the New Version

Installation:
```powershell
pip install httpx
```

Usage (same as before):
```powershell
python main.py
```

The async nature is transparent to the user - the script runs exactly the same way!

## Performance Improvements

- **API Calls Reduced**: From `1 + N` calls to just `⌈N/100⌉` calls (pagination only)
- **Image Downloads**: Concurrent async operations instead of sequential
- **Memory Efficiency**: Streaming responses with httpx
- **Network Efficiency**: Connection pooling and keep-alive

## Backward Compatibility

The old version has been saved as `main_old.py` for reference.
The output format remains exactly the same - JSON structure unchanged.
