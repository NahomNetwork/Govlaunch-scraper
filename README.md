# GovLaunch Products Scraper

A Python web scraper for extracting product information from [govlaunch.com/products](https://govlaunch.com/products).

## Features

This scraper collects comprehensive product information including:

### Product Information
- **Product name** - The official product name
- **Short description** - Brief product description from the listing
- **Long description** - Detailed product description (from the about section)
- **Categories** - List of product categories/tags
- **Product logo** - Downloaded as an image file
- **Screenshots** - All product screenshots downloaded as image files
- **Website URL** - Product website link
- **LinkedIn URL** - Product LinkedIn profile (if available)

### Company Information (Sidebar)
- **Company name** - The company/vendor name
- **Company logo** - Downloaded as an image file
- **Company description** - About the company
- **Website URL** - Company website
- **LinkedIn URL** - Company LinkedIn profile (if available)

## Installation

1. Make sure you have Python 3.12 or higher installed

2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

   Or install manually:
   ```powershell
   pip install httpx
   ```

## Usage

Run the scraper:
```powershell
python main.py
```

The script will:
1. Fetch all products from the GovLaunch directory
2. For each product, retrieve detailed information
3. Download all images (logos and screenshots)
4. Save everything to the `products_data` directory

## Output Structure

```
products_data/
├── products.json          # All product data in JSON format
└── images/
    ├── logos/             # Product logos
    ├── screenshots/       # Product screenshots
    └── company_logos/     # Company/vendor logos
```

### JSON Data Structure

```json
[
  {
    "product_name": "Product Name",
    "short_description": "Brief description",
    "long_description": "Detailed description",
    "categories": ["Category 1", "Category 2"],
    "website_url": "https://example.com",
    "linkedin_url": "https://linkedin.com/company/example",
    "logo_url": "https://...",
    "logo_file": "products_data/images/logos/product.png",
    "screenshots_urls": ["https://...", "https://..."],
    "screenshot_files": ["products_data/images/screenshots/product_1.png"],
    "company": {
      "name": "Company Name",
      "description": "Company description",
      "website_url": "https://company.com",
      "linkedin_url": "https://linkedin.com/company/...",
      "logo_url": "https://...",
      "logo_file": "products_data/images/company_logos/company.png"
    }
  }
]
```

## Technical Details

- **Architecture**: Class-based async design using `httpx`
- **API Endpoint**: Uses GovLaunch's GraphQL API
- **Performance**: Async/await for concurrent image downloads
- **Efficiency**: Single query fetches all product details (no separate detail calls)
- **Rate Limiting**: Includes delays between requests to be respectful to the server
- **Pagination**: Automatically handles pagination to fetch all products
- **Error Handling**: Gracefully handles network errors and missing data
- **Image Downloads**: Sanitizes filenames and preserves file extensions

## Schema Reference

The scraper uses the GraphQL schema defined in `fields.json` to query only the necessary fields from the API.

## Notes

- The scraper respects rate limits with built-in delays
- Images are downloaded with appropriate file extensions
- Filenames are sanitized to be filesystem-safe
- Progress is displayed in the console during execution