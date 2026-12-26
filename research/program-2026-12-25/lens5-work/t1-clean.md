## Reading List: Linear Algebra

First time through linear algebra? Work through these articles in order, from matrix multiplication to linear independence.

1. [Matrix Multiplication](Matrix_Multiplication) walks through multiplying two matrices entry by entry. Rules and properties of the product come after. There's also an interactive stepper that walks through the product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) covers the product of two matrices in full.
3. [Singular Value Decomposition](Singular_Value_Decomposition) covers the SVD factorisation $A = U \Sigma V^T$ and rank-1 approximation. The worked Python example ends with a reconstruction check.
4. [Outer Product](Outer_Product) covers $A = \mathbf u \mathbf v^T$. Take the pairs one at a time, $a_{ij} = u_i v_j$. What comes out has rank 1. They are, in short, the rank-1 building blocks.
5. [Gram Matrices](Gram_Matrices) introduces the Gram matrix $G = A^T A$ of a set of vectors. Symmetric, and positive definite. For the SVD side of it, see item 3.
6. [Linear Independence](Linear_Independence) puts the definition first: only the trivial combination gives zero. Matrix form included. So is the rank of that matrix, and what independence says about it.
