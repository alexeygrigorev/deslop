## Linear Algebra

We’ll cover:
- Matrix multiplication
- Outer product
- Gram matrices
- SVD
- Linear independence

You don’t need to know anything about these topics to go through this appendix. However, I do assume that you know what a vector is, and you are comfortable with doing basic algebra operations with them. Also, some of the examples contain Python code, so knowing the basics of Python language will be helpful. 


## Matrix Multiplication

The smallest possible matrix is a 1x1 matrix. We can generalize this idea and define a vector as a matrix with only one row or only one column:

We can add two vectors of the same size element-wise: 

We can also multiply a vector by a scalar, which is just a number: 

In this appendix, we will use bold lowercase letters to refer to vectors, e.g. $\mathbf x$, and bold capital letters for matrices, e.g. $\mathbf X$.

We can multiply two matrices together. For example, let’s consider two matrices:

To multiply them, we use the following rule:

The result is a 3x3 matrix, where each entry is the dot product of the corresponding row of the first matrix and column of the second matrix:

For example, the entry in the first row and first column is

To compute this value, we multiply corresponding elements of the first row of X and the first column of X and sum them up:

We can also view this operation as three matrices of size 3x1:

Multiplying X and Z can be seen as applying the distributive property:

After doing it, we obtain

This looks quite interesting. We can view each of these matrices as three column vectors:

Then the matrix X can be seen as a collection of three column vectors, and Z is a collection of three numbers:

Thus, the product XZ can be viewed as

Here $\mathbf x_i$ is the i-th column of X, and $z_i$ is the i-th element of Z.

This also gives us another interpretation of matrix multiplication: to compute the product of two matrices, we can break these matrices into smaller matrices, and then multiply them normally.

Let’s return to our original example. We can split the first matrix into three rows:

And the second matrix into three columns:

When we multiply X and X, we can view it as 

Here $\mathbf x_i$ is the i-th row of X, and $\mathbf x^j$ is the j-th column of X. 

To get the final result, we just need to multiply these matrices together:

The result is the same as before:

We can perform the same operation with different sizes of matrices. For example, let X be a 3x5 matrix and Z be a 5x2 matrix: 

What will be the result? To figure it out, let’s first check the dimensions. To perform matrix multiplication, the number of columns in the left matrix must be the same as the number of rows in the right matrix. In our case, X has 5 columns and Z has 2 rows, so we can multiply these matrices. The result will be a 3x2 matrix.

To compute the first column of the result, we apply the distributive property again:

Here $\mathbf x_i$ is the i-th row of X, and $\mathbf z_j$ is the first column of Z. To compute the first element of the result, we do

To get the second column of the result, we can apply the same idea:

So the final result is

We can also interpret this as outer product of two vectors: 

It produces a 3x2 matrix, where each element is

For example, the element in the first row and second column is

Let’s compute it:

It’s the same as before. 

Now we know what matrix multiplication is and how to perform this operation. Let’s summarize what we learned:
- To multiply two matrices, the number of columns in the left matrix must be the same as the number of rows in the right matrix.
- To compute the entry in the i-th row and j-th column of the result, we take the dot product of the i-th row of the left matrix and the j-th column of the right matrix.
- To compute the product of two matrices, we can break these matrices into smaller matrices, and then multiply them together.

In this section, we’ll talk about a special kind of matrix multiplication that produces a rank-1 matrix. We will see that it’s the same as the outer product of two vectors. 

Let $\mathbf x\in\mathbb R^m$ and $\mathbf y\in\mathbb R^n$. Then the outer product of $\mathbf x$ and $\mathbf y$ is 

It’s a matrix of size $m\times n$: 

Since $\mathbf x\in\mathbb R^m$, we can view it as a column vector:

And since $\mathbf y\in\mathbb R^n$, we can view it as a row vector:

Thus, the outer product of $\mathbf x$ and $\mathbf y$ is nothing else but the matrix X:

Each entry of X is computed as 

For example, let $\mathbf x} = \begin{bmatrix} 1 \\ 2 \\ 3 \end{bmatrix}$ and $\mathbf y} = \begin{bmatrix} 4 & 5 & 6 \end{bmatrix}$. Then the outer product of $\mathbf x$ and $\mathbf y$ is 

To compute the first element, we do 

To compute the second element, we do 

And so on. The final result is 

The outer product of two vectors can be seen as a rank-1 matrix. It’s also possible to view it as a sum of rank-1 matrices:

To do it, we first write $\mathbf x$ and $\mathbf y$ as sums:

Here $\mathbf x_i = \begin{bmatrix} x_i \\ x_i \end{bmatrix}$ and $\mathbf y_i = \begin{bmatrix} y_i & y_i & \cdots & y_i \end{bmatrix}$. So the outer product is 

Let’s return to our example. We have

So

To check it, we can compute the sum:

It’s the same as the outer product of $\mathbf x$ and $\mathbf y$, so the decomposition is correct. 

In this section, we’ll cover:
- Gram matrices
- SVD

Let $\mathbf X}$ be a matrix of size $m\times n$: 

Here each column of X is a vector, i.e. $\mathbf x_i \in \mathbb R^m$. We can also see row X as a vector of size $n$: $\mathbf x_i = (x_{i1}, x_{i2}, \dots, x_{in})$. 

The Gram matrix of X is $\mathbf G} = \mathbf X^T \mathbf X$. It’s a square matrix of size $n\times n$: 

The entry in the i-th row and j-th column of G is the dot product of the i-th column and j-th column of X:

To see this, note that the i-th column of $\mathbf X^T$ is the same as the i-th row of X, so when we multiply $\mathbf X^T \mathbf X$, we get a matrix where each entry is a dot product of two columns of X. 

For example, let X be 

Then the Gram matrix of X is 

To compute the entry in the first row and second column, we do

To compute the entry in the second row and second column, we do

And so on. Thus, the final result is 

It’s a symmetric matrix, i.e. $G_{ij} = G_{ji}$ for all i and j. Also, if the vectors $\mathbf x_i$ are linearly independent, then the matrix G is positive definite: $\mathbf x^T G \mathbf x > 0$ for all $\mathbf x \ne 0$.

The eigenvalues of the Gram matrix X are the squares of the singular values of X. Let $\sigma_1, \sigma_2, \dots, \sigma_n$ be the singular values of X, and let $\lambda_1, \lambda_2, \dots, \lambda_n$ be the eigenvalues of G. Then $\lambda_i = \sigma_i^2$ for all i. 

To see this, note that G is a Gram matrix, so it’s symmetric and thus has real eigenvalues. Also, the Gram matrix of X is X. So the eigenvalues of G are the same as the eigenvalues of X. But we already know that the eigenvalues of X are the squares of the singular values of X. Therefore, the eigenvalues of G are the squares of the singular values of X.

Let $\mathbf X}$ be a matrix of size $m\times n}$ of rank r. Then there exist matrices U, $\Sigma\in\mathbb R^{m\times n}$ and V of size $n\times m$ such that $\mathbf X} = \mathbf U \Sigma \mathbf V^T$, and the entries of $\Sigma$ are

where $\sigma_i$ are the singular values of X.

The matrix U is orthogonal, and the matrix V is orthogonal. 

To see this, note that if $m \le n$, then we can pad X with $n-m$ rows to get a matrix of
