Model: mira (Muse Wonder)
Genre: course-lesson
Topic: spreadsheet formulas for beginners
Prompt: Write a course lesson about spreadsheet formulas for beginners

# Lesson: Spreadsheet Formulas for Beginners

Spreadsheets become truly powerful when you stop typing calculated answers and start writing **formulas**. A formula tells the spreadsheet to compute a result for you, and it updates automatically whenever the underlying numbers change. In this lesson, we will master the essentials that every beginner needs.

## Your first formula

Every formula begins with an equals sign. Click a cell, type `=`, and then build your calculation using cell references instead of fixed numbers:

```
=B2 + B3
```

Here, `B2` and `B3` are **cell references**. If the value in either cell changes, the result updates instantly, which is the entire point of using a spreadsheet rather than a calculator.

## Essential functions

Functions are pre-built formulas that perform common tasks:

- **SUM** — adds a range of cells: `=SUM(A1:A10)`
- **AVERAGE** — calculates the mean: `=AVERAGE(B2:B20)`
- **MIN and MAX** — find the smallest and largest values in a range
- **COUNT** — counts how many cells contain numbers
- **IF** — makes a decision: `=IF(C2>=50, "Pass", "Fail")`

## Relative and absolute references

When you copy a formula down a column, references adjust automatically; `=A1+B1` becomes `=A2+B2`. This is a **relative reference**. Sometimes you need one reference to stay fixed, for example a tax rate stored in a single cell. Use dollar signs to create an **absolute reference**, like `$D$1`, which does not change when copied.

## Practice exercise

Create a small shopping list with items, quantities, and prices. Add a column that multiplies quantity by price, then use SUM to calculate the total. Experiment by changing a price and watch the total update. In the next lesson, we will learn how to sort, filter, and visualize your data with charts.
