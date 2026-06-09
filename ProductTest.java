package tests;

import org.testng.Assert;
import org.testng.annotations.AfterMethod;
import org.testng.annotations.BeforeMethod;
import org.testng.annotations.Test;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.support.ui.Select;
import java.util.List;

public class ProductTest {

    WebDriver driver;

    @BeforeMethod
    public void setUp() {
        driver = new ChromeDriver();
        driver.manage().window().maximize();
        driver.get("https://www.saucedemo.com");
        // Login before each test
        driver.findElement(By.id("user-name")).sendKeys("standard_user");
        driver.findElement(By.id("password")).sendKeys("secret_sauce");
        driver.findElement(By.id("login-button")).click();
    }

    @Test(description = "Verify inventory page loads with products")
    public void testInventoryPageLoads() {
        List<WebElement> products = driver.findElements(By.className("inventory_item"));
        Assert.assertTrue(products.size() > 0, "Products should be displayed on inventory page");
        Assert.assertEquals(products.size(), 6, "SauceDemo should show 6 products");
    }

    @Test(description = "Verify product name and price are displayed")
    public void testProductDetailsVisible() {
        WebElement productName = driver.findElement(By.className("inventory_item_name"));
        WebElement productPrice = driver.findElement(By.className("inventory_item_price"));
        Assert.assertTrue(productName.isDisplayed(), "Product name should be visible");
        Assert.assertTrue(productPrice.isDisplayed(), "Product price should be visible");
    }

    @Test(description = "Verify products can be sorted by price low to high")
    public void testSortByPriceLowToHigh() {
        Select sortDropdown = new Select(driver.findElement(By.className("product_sort_container")));
        sortDropdown.selectByValue("lohi");
        List<WebElement> prices = driver.findElements(By.className("inventory_item_price"));
        double firstPrice = Double.parseDouble(prices.get(0).getText().replace("$", ""));
        double lastPrice = Double.parseDouble(prices.get(prices.size() - 1).getText().replace("$", ""));
        Assert.assertTrue(firstPrice <= lastPrice, "Products should be sorted low to high");
    }

    @Test(description = "Verify clicking product name opens product detail page")
    public void testProductDetailNavigation() {
        String productName = driver.findElement(By.className("inventory_item_name")).getText();
        driver.findElement(By.className("inventory_item_name")).click();
        WebElement detailName = driver.findElement(By.className("inventory_details_name"));
        Assert.assertEquals(detailName.getText(), productName, "Product detail page should show correct product");
    }

    @Test(description = "Verify Add to Cart button exists for each product")
    public void testAddToCartButtonVisible() {
        List<WebElement> addToCartButtons = driver.findElements(By.cssSelector("[data-test^='add-to-cart']"));
        Assert.assertEquals(addToCartButtons.size(), 6, "Each product should have an Add to Cart button");
    }

    @AfterMethod
    public void tearDown() {
        if (driver != null) driver.quit();
    }
}
