## Reading List: Linear Algebra

First time through linear algebra? Work through these articles in order, from matrix multiplication to linear independence.

1. [Matrix Multiplication](Matrix_Multiplication) multiplies two matrices entry by entry, and has an interactive stepper that walks through the product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) gives the entry formula $c_{ij} = \sum_k a_{ik} b_{kj}$ and five ways to compute the product: row by column, column at a time, row at a time, as a sum of outer products, and in blocks.
3. [Singular Value Decomposition](Singular_Value_Decomposition) factorises $A = U \Sigma V^T$, builds rank-1 approximations, and works a Python example that ends by checking the reconstruction.
4. [Outer Product](Outer_Product) gives $A = \mathbf u \mathbf v^T$: every entry is a pairwise product, $a_{ij} = u_i v_j$, and the result has rank 1.
5. [Gram Matrices](Gram_Matrices): $G = A^T A$ for a set of vectors. The matrix is symmetric and positive definite, and it connects to the SVD.
6. [Linear Independence](Linear_Independence): a set of vectors is independent when only the trivial combination gives zero, with the matrix form and the connection to rank.
