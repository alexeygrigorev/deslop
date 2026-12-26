## Linear Algebra

We'll cover:
- Matrix multiplication
- Outer product
- Gram matrices
- Linear independence
- SVD

You don't need to know anything about linear algebra to go through this section. Just basic algebra from school will be sufficient. 


## 1. Matrix Multiplication

The first thing we encounter in linear algebra is matrix multiplication. 

Suppose we have two matrices

How do we multiply them? The result is another matrix where each entry is computed as the dot product of the row from the first matrix and the column from the second matrix:

For example, the entry c11 is 

Once we know this, we can compute the full multiplication result. Let's do it together. First, I'll show the full result, and then we'll go through each step.

The result is 

Let's verify it. To compute c11, we take the first row of A and the first column of B:

And indeed, the dot product of (1, 2, 3) and (1, 0, -1) is 1.

To compute c12, we take the first row of A and the second column of B:

The dot product of (1, 2, 3) and (0, 1, 1) is 5. 

We can compute the rest of the entries in the same way.

Now let's try another example. Consider two matrices

Multiply them:

The result is a 3x3 matrix:

To compute the entry in the first row and first column, we take the first row of the first matrix and the first column of the second matrix:

The dot product of (1, 0, -1) and (1, 1, 1) is 0. So the entry is 0.

To compute the entry in the first row and second column, we take the first row of the first matrix and the second column of the second matrix:

The dot product of (1, 0, -1) and (0, 1, 0) is 0. So the entry is 0. 

To compute the entry in the first row and third column, we take the first row of the first matrix and the third column of the second matrix:

The dot product of (1, 0, -1) and (0, 0, 1) is -1. So the entry is -1.

To compute the entry in the second row and first column, we take the second row of the first matrix and the first column of the second matrix:

The dot product of (2, 1, 0) and (1, 1, 1) is 3. So the entry is 3.

To compute the entry in the second row and second column, we take the second row of the first matrix and the second column of the second matrix:

The dot product of (2, 1, 0) and (0, 1, 0) is 1. So the entry is 1. 

To compute the entry in the second row and third column, we take the second row of the first matrix and the third column of the second matrix:

The dot product of (2, 1, 0) and (0, 0, 1) is 0. So the entry is 0.

To compute the entry in the third row and first column, we take the third row of the first matrix and the first column of the second matrix:

The dot product of (1, 2, 3) and (1, 1, 1) is 6. So the entry is 6.

To compute the entry in the third row and second column, we take the third row of the first matrix and the second column of the second matrix:

The dot product of (1, 2, 3) and (0, 1, 0) is 2. So the entry is 2. 

To compute the entry in the third row and third column, we take the third row of the first matrix and the third column of the second matrix:

The dot product of (1, 2, 3) and (0, 0, 1) is 3. So the entry is 3.

Putting all these entries together, we obtain the following matrix:

We can check that it's correct. Let X be the matrix we just computed. Then 

But this is not the same as the original matrix A. So our multiplication is wrong. Where is the mistake?

Oh, I see. I made a typo when I computed the entry in the third row and first column. The correct calculation is 

The dot product of (1, 2, 3) and (1, 1, 1) is 6, not 1. So the correct answer is 

Now let's try to do one more multiplication. Consider two matrices

The result of the multiplication is 

Let X be this matrix. Then 

Since A is a 3x2 matrix, X should be a 3x2 matrix as well. And indeed, it is.

To compute the entry in the first row and first column of X, we take the first row of A and the first column of B:

The dot product of (1, 2) and (1, 1) is 3. So the entry is 3.

To compute the entry in the first row and second column of X, we take the first row of A and the second column of B:

The dot product of (1, 2) and (0, 1) is 2. So the entry is 2.

To compute the entry in the second row and first column of X, we take the second row of A and the first column of B:

The dot product of (3, 4) and (1, 1) is 7. So the entry is 7.

To compute the entry in the second row and second column of X, we take the second row of A and the second column of B:

The dot product of (3, 4) and (0, 1) is 4. So the entry is 4.

To compute the entry in the third row and first column of X, we take the third row of A and the first column of B:

The dot product of (5, 6) and (1, 1) is 11. So the entry is 11.

To compute the entry in the third row and second column of X, we take the third row of A and the second column of B:

The dot product of (5, 6) and (0, 1) is 6. So the entry is 6.

Putting all these entries together, we obtain the following matrix:

Indeed, it's the same as the original matrix B. So our multiplication is correct. 

In summary, to multiply two matrices, we compute the dot product of rows of the first matrix with columns of the second matrix.

In the previous sections, we multiplied 3x2 matrices with 2x2 matrices, 3x3 matrices with 3x3 matrices, and 2x3 matrices with 3x2 matrices. In other words, if the first matrix is of size mxn, then the second matrix is of size nxp, and the result is an mxp matrix.

Here are some properties of matrix multiplication:

- Associative: A(BC) = (AB)C
- Distributive: A(B + C) = AB + AC
- Not commutative: AB is not necessarily equal to BA

For a detailed list of properties, see here.
