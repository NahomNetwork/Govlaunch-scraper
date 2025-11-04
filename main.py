import asyncio
import json
import re
from pathlib import Path
from urllib.parse import urlparse

import httpx


class GovLaunchScraper:
    """Async scraper for GovLaunch products directory"""

    API_URL = "https://ztqznif1gj.execute-api.us-west-2.amazonaws.com/production"

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:144.0) Gecko/20100101 Firefox/144.0",
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.5",
        "Referer": "https://govlaunch.com/",
        "content-type": "application/json",
        "Origin": "https://govlaunch.com",
        "Connection": "keep-alive",
    }

    def __init__(self, output_dir="products_data"):
        """Initialize the scraper with output directory"""
        self.output_dir = Path(output_dir)
        self.images_dir = self.output_dir / "images"
        self.products_file = self.output_dir / "products.json"

        # Create directories
        self.output_dir.mkdir(exist_ok=True)
        self.images_dir.mkdir(exist_ok=True)
        (self.images_dir / "logos").mkdir(exist_ok=True)
        (self.images_dir / "screenshots").mkdir(exist_ok=True)
        (self.images_dir / "company_logos").mkdir(exist_ok=True)

    @staticmethod
    def sanitize_filename(filename):
        """Sanitize filename to be safe for filesystem"""
        # Remove or replace invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', "_", filename)
        # Limit length
        if len(filename) > 200:
            filename = filename[:200]
        return filename

    async def download_image(self, client, url, filepath):
        """Download an image from URL to filepath"""
        if not url:
            return None

        try:
            response = await client.get(url, timeout=30.0)
            response.raise_for_status()

            with open(filepath, "wb") as f:
                f.write(response.content)

            print(f"  Downloaded: {filepath.name}")
            return str(filepath)
        except Exception as e:
            print(f"  Error downloading {url}: {e}")
            return None

    async def get_all_products(self, client, max_pages=None):
        """Fetch all products with full details using pagination

        Args:
            client: httpx AsyncClient
            max_pages: Maximum number of pages to fetch (None for all pages)
        """
        all_products = []
        cursor = None
        page = 0

        print("Fetching all products with details...")
        if max_pages:
            print(f"(Limited to {max_pages} page(s) for testing)")

        while True:
            page += 1
            print(f"\nFetching page {page}...")

            payload = {
                "operationName": "SearchProducts",
                "variables": {
                    "name": "",
                    "tags": [],
                    "limit": 100,
                },
                "query": """
                    query SearchProducts($tags: [String!], $name: String, $limit: Int, $cursor: Cursor) {
                        searchProducts(tags: $tags, name: $name, limit: $limit, cursor: $cursor) {
                            items {
                                _id
                                slug
                                name
                                description
                                about
                                logo
                                screenshots {
                                    url
                                    alt
                                }
                                link
                                socialMedia {
                                    linkedin
                                }
                                tags {
                                    _id
                                    name
                                    slug
                                }
                                company {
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
                            pageInfo {
                                startCursor
                                endCursor
                                hasPreviousPage
                                hasNextPage
                            }
                        }
                    }
                """,
            }

            if cursor:
                payload["variables"]["cursor"] = cursor

            try:
                response = await client.post(
                    self.API_URL, headers=self.HEADERS, json=payload, timeout=30.0
                )
                response.raise_for_status()
                data = response.json()

                # Debug: Check for errors in response
                if "errors" in data:
                    print(f"GraphQL Errors: {json.dumps(data['errors'], indent=2)}")
                    break

                items = data.get("data", {}).get("searchProducts", {}).get("items", [])
                page_info = (
                    data.get("data", {}).get("searchProducts", {}).get("pageInfo", {})
                )

                all_products.extend(items)
                print(f"  Found {len(items)} products (total: {len(all_products)})")

                # Check if we've reached the max pages limit
                if max_pages and page >= max_pages:
                    print(f"  Reached max pages limit ({max_pages})")
                    break

                if not page_info.get("hasNextPage"):
                    break

                cursor = page_info.get("endCursor")
                await asyncio.sleep(0.5)  # Be nice to the server

            except httpx.HTTPStatusError as e:
                print(f"HTTP Error fetching products page {page}: {e}")
                print(f"Response content: {e.response.text}")
                break
            except Exception as e:
                print(f"Error fetching products page {page}: {e}")
                break

        print(f"\nTotal products found: {len(all_products)}")
        return all_products

    async def process_product(self, client, product):
        """Process a single product: download images"""
        slug = product.get("slug")
        name = product.get("name")
        print(f"\nProcessing: {name} ({slug})")

        # Prepare product data structure
        screenshots_raw = product.get("screenshots", [])
        screenshots_urls = [s.get("url") for s in screenshots_raw if s.get("url")]

        processed_data = {
            "product_name": product.get("name"),
            "short_description": product.get("description"),
            "long_description": product.get("about"),
            "categories": [tag.get("name") for tag in product.get("tags", [])],
            "website_url": product.get("link"),
            "linkedin_url": product.get("socialMedia", {}).get("linkedin")
            if product.get("socialMedia")
            else None,
            "logo_url": product.get("logo"),
            "logo_file": None,
            "screenshots_urls": screenshots_urls,
            "screenshot_files": [],
            "company": {},
        }

        # Process company information
        company = product.get("company")
        if company:
            processed_data["company"] = {
                "name": company.get("name"),
                "description": company.get("description"),
                "website_url": company.get("site"),
                "linkedin_url": company.get("socialMedia", {}).get("linkedin")
                if company.get("socialMedia")
                else None,
                "logo_url": company.get("logo"),
                "logo_file": None,
            }

            # Download company logo
            if company.get("logo"):
                safe_company_name = self.sanitize_filename(
                    company.get("name", "unknown")
                )
                ext = Path(urlparse(company.get("logo")).path).suffix or ".png"
                company_logo_path = (
                    self.images_dir / "company_logos" / f"{safe_company_name}{ext}"
                )
                company_logo_file = await self.download_image(
                    client, company.get("logo"), company_logo_path
                )
                if company_logo_file:
                    processed_data["company"]["logo_file"] = company_logo_file

        # Download product logo
        if product.get("logo"):
            safe_name = self.sanitize_filename(product.get("name", slug))
            ext = Path(urlparse(product.get("logo")).path).suffix or ".png"
            logo_path = self.images_dir / "logos" / f"{safe_name}{ext}"
            logo_file = await self.download_image(
                client, product.get("logo"), logo_path
            )
            if logo_file:
                processed_data["logo_file"] = logo_file

        # Download screenshots
        screenshots = product.get("screenshots", [])
        if screenshots:
            print(f"  Downloading {len(screenshots)} screenshots...")
            for i, screenshot_obj in enumerate(screenshots, 1):
                screenshot_url = screenshot_obj.get("url")
                if not screenshot_url:
                    continue

                safe_name = self.sanitize_filename(product.get("name", slug))
                ext = Path(urlparse(screenshot_url).path).suffix or ".png"
                screenshot_path = (
                    self.images_dir / "screenshots" / f"{safe_name}_screenshot_{i}{ext}"
                )
                screenshot_file = await self.download_image(
                    client, screenshot_url, screenshot_path
                )
                if screenshot_file:
                    processed_data["screenshot_files"].append(screenshot_file)

        await asyncio.sleep(0.2)  # Rate limiting
        return processed_data

    async def scrape(self, max_pages=None):
        """Main scraping function

        Args:
            max_pages: Maximum number of pages to fetch (None for all pages, use 1 for testing)
        """
        print("=" * 60)
        print("GovLaunch Products Scraper")
        print("=" * 60)

        async with httpx.AsyncClient() as client:
            # Step 1: Get all products with full details
            all_products = await self.get_all_products(client, max_pages=max_pages)

            if not all_products:
                print("No products found!")
                return

            # Step 2: Process each product (download images)
            print("\n" + "=" * 60)
            print("Processing products and downloading images...")
            print("=" * 60)

            processed_products = []

            for i, product in enumerate(all_products, 1):
                print(f"\n[{i}/{len(all_products)}]", end=" ")
                try:
                    processed = await self.process_product(client, product)
                    if processed:
                        processed_products.append(processed)
                except Exception as e:
                    print(f"Error processing product: {e}")

            # Step 3: Save results
            print("\n" + "=" * 60)
            print("Saving results...")
            print("=" * 60)

            with open(self.products_file, "w", encoding="utf-8") as f:
                json.dump(processed_products, f, indent=2, ensure_ascii=False)

            print(f"\nSuccessfully processed {len(processed_products)} products")
            print(f"Data saved to: {self.products_file}")
            print(f"Images saved to: {self.images_dir}")
            print("\nSummary:")
            print(
                f"  - Products with logos: {sum(1 for p in processed_products if p.get('logo_file'))}"
            )
            print(
                f"  - Products with screenshots: {sum(1 for p in processed_products if p.get('screenshot_files'))}"
            )
            print(
                f"  - Companies with logos: {sum(1 for p in processed_products if p.get('company', {}).get('logo_file'))}"
            )


async def main():
    """Entry point for async execution"""
    scraper = GovLaunchScraper()

    # For testing: limit to 1 page. Set to None for all products
    await scraper.scrape(max_pages=1)  # Change to None for full scrape


if __name__ == "__main__":
    asyncio.run(main())
