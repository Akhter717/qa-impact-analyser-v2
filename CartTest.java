package tests;

import org.testng.Assert;
import org.testng.annotations.AfterMethod;
import org.testng.annotations.BeforeMethod;
import org.testng.annotations.Test;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import java.util.List;

public class CartTest {

    WebDriver driver;

    @BeforeMethod
    public void setUp() {
        driver = new ChromeDriver();
        driver.manage().window().maximize();
        driver.get("https://www.saucedemo.com");
        driver.findElement(By.id("user-name")).sendKeys("standard_user");
        driver.findElement(By.id("password")).sendKeys("secret_sauce");
        driver.findElement(By.id("login-button")).click();
    }

    @Test(description = "Verify adding a product to cart updates cart badge count")
    public void testAddToCartUpdatesBadge() {
        driver.findElement(By.cssSelector("[data-test='add-to-cart-sauce-labs-backpack']")).click();
        WebElement cartBadge = driver.findElement(By.className("shopping_cart_badge"));
        Assert.assertEquals(cartBadge.getText(), "1", "Cart badge should show 1 after adding one item");
    }

    @Test(description = "Verify cart page shows added product")
    public void testCartContainsAddedProduct() {
        driver.findElement(By.cssSelector("[data-test='add-to-cart-sauce-labs-backpack']")).click();
        driver.findElement(By.className("shopping_cart_link")).click();
        List<WebElement> cartItems = driver.findElements(By.className("cart_item"));
        Assert.assertEquals(cartItems.size(), 1, "Cart should contain exactly one item");
    }

    @Test(description = "Verify removing a product from cart clears badge")
    public void testRemoveFromCart() {
        driver.findElement(By.cssSelector("[data-test='add-to-cart-sauce-labs-backpack']")).click();
        driver.findElement(By.cssSelector("[data-test='remove-sauce-labs-backpack']")).click();
        List<WebElement> cartBadge = driver.findElements(By.className("shopping_cart_badge"));
        Assert.assertEquals(cartBadge.size(), 0, "Cart badge should disappear after removing item");
    }

    @Test(description = "Verify multiple items can be added to cart")
    public void testAddMultipleItems() {
        driver.findElement(By.cssSelector("[data-test='add-to-cart-sauce-labs-backpack']")).click();
        driver.findElement(By.cssSelector("[data-test='add-to-cart-sauce-labs-bike-light']")).click();
        WebElement cartBadge = driver.findElement(By.className("shopping_cart_badge"));
        Assert.assertEquals(cartBadge.getText(), "2", "Cart badge should show 2 items");
    }

    @AfterMethod
    public void tearDown() {
        if (driver != null) driver.quit();
    }
}
