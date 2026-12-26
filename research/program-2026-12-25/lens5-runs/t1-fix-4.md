## Reading List: Linear Algebra

If you haven't studied linear algebra before, read the six matrix articles from this wiki in the order I list them here. They start with multiplication, continue with the SVD, the outer product and the Gram matrix, and end with linear independence.

1. [Matrix Multiplication](Matrix_Multiplication) shows how we compute each entry when we multiply two matrices. The article also goes through the rules of the product and its properties. There's also an interactive stepper that walks through the product.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) covers the product of two matrices in full, on its own page.
3. [Singular Value Decomposition](Singular_Value_Decomposition) covers the SVD factorisation $A = U \Sigma V^T$ and rank-1 approximation. It also has a worked Python example that includes the reconstruction check.
4. [Outer Product](Outer_Product) covers $A = \mathbf u \mathbf v^T$. To get the entry $a_{ij}$, we multiply element $i$ of $\mathbf u$ by element $j$ of $\mathbf v$, so $a_{ij} = u_i v_j$. The result always has rank 1 and we use such matrices as building blocks.
5. [Gram Matrices](Gram_Matrices) introduces the Gram matrix $G = A^T A$ of a set of vectors. You'll see that this matrix is symmetric and positive definite, and then the article relates it to the SVD.
6. [Linear Independence](Linear_Independence) explains when a set of vectors is independent. This is the case when we can't get zero by combining the vectors, except with the trivial combination. Then it writes the same condition in matrix form and relates independence to rank.
