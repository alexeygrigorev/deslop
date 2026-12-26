Model: mira (Muse Wonder)
Genre: course-lesson
Topic: introduction to Python variables
Prompt: Write a course lesson about introduction to Python variables

# Lesson: Introduction to Python Variables

Welcome to your first lesson on Python variables! By the end of this lesson, you will understand what variables are, how to create them, and how to use them in simple programs. Let's get started.

## What is a variable?

A **variable** is a name that refers to a value stored in your computer's memory. Think of a variable as a labeled box: the label is the name, and inside the box you place a value, such as a number or a piece of text. Whenever you use the name in your code, Python retrieves the value from the box.

## Creating a variable

In Python, you create a variable with the **assignment operator**, the equals sign:

```python
age = 25
name = "Maria"
price = 19.99
```

Notice that you do not need to declare the type of the variable in advance. Python figures out automatically whether the value is a whole number, a decimal number, or a string of text.

## Naming rules

Variable names must follow a few simple rules:

- They can contain letters, numbers, and underscores, but they cannot start with a number.
- They cannot contain spaces; use underscores instead, as in `first_name`.
- They cannot be Python keywords, such as `if`, `for`, or `class`.

Choose descriptive names. A variable called `total_price` is far easier to understand than one called `tp`.

## Changing and using values

Variables are called variables because their values can vary. You can update a variable at any time:

```python
score = 10
score = score + 5
print(score)  # Output: 15
```

## Practice exercise

Create variables for your name, your age, and your favorite number. Then print a sentence that uses all three. In the next lesson, we will explore Python's main data types in more depth.
