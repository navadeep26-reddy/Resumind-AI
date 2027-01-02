# Supermarket Billing System

A Java console checkout that keeps a product catalog and running subtotal in memory. Add a product, buy quantities by ID and print the bill when you exit.

## Skills demonstrated

[![Java](https://img.shields.io/static/v1?label=&message=Java&color=ddf4ff&style=flat)](https://github.com/topics/java) [![Console application](https://img.shields.io/static/v1?label=&message=Console%20application&color=ddf4ff&style=flat)](https://github.com/topics/console-application) [![Object oriented programming](https://img.shields.io/static/v1?label=&message=Object%20oriented%20programming&color=ddf4ff&style=flat)](https://github.com/topics/object-oriented-programming) [![ArrayList](https://img.shields.io/static/v1?label=&message=ArrayList&color=ddf4ff&style=flat)](https://github.com/topics/arraylist) [![Billing system](https://img.shields.io/static/v1?label=&message=Billing%20system&color=ddf4ff&style=flat)](https://github.com/topics/billing-system)

Java classes, ArrayList, Scanner, input validation, loops and formatted console output.

## Compile and run

Install a JDK with `javac` and `java` on your PATH. From the folder containing [Main.java](Main.java), run

```bash
javac Main.java
java Main
```

| Menu option | Action |
| --- | --- |
| `1` | Add a product with a unique ID, name and price |
| `2` | List available products, select an ID and enter a positive quantity |
| `0` | Print the subtotal, 5% GST and final amount, then exit |

## Example checkout

Choose `2`, enter product ID `1` for rice and buy two units. Choose `2` again, enter ID `2` for milk and buy one unit. Enter `0` to finish.

```text
Total Amount = Rs. 130.00
GST (5%) = Rs. 6.50
Final Amount = Rs. 136.50
```

The program starts with rice, milk, bread, eggs and oil. Restarting resets the catalog and subtotal. To change the starting prices, edit the `new Product(...)` entries in `Main.java` and recompile.
