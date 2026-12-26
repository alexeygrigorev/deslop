## Reading List: Linear Algebra

We go through six pages in order and multiply two matrices in the first one. Then we get to the SVD, where we look at the factorisation and its rank-1 approximations and check the reconstruction in Python. You need only school algebra, plus a little Python for the SVD example.

1. [Matrix Multiplication](Matrix_Multiplication): multiply two matrices entry by entry and compute a full product in the interactive stepper.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): each entry of the product is $c_{ij} = \sum_k a_{ik} b_{kj}$, and we compute the whole product five ways. Row by column. A column at a time. A row at a time. As a sum of outer products. In blocks. The product is associative and distributive, but in general it isn't commutative.
3. [Singular Value Decomposition](Singular_Value_Decomposition): we factorise a matrix as $A = U \Sigma V^T$ and then use rank-1 terms to get an approximation of $A$. A Python example checks the reconstruction.
4. [Outer Product](Outer_Product): the SVD's rank-1 terms. $A = \mathbf u \mathbf v^T$ is a matrix. Its entry $a_{ij} = u_i v_j$ is one element of $\mathbf u$ multiplied by one element of $\mathbf v$.
5. [Gram Matrices](Gram_Matrices): the matrix $G = A^T A$ contains the dot products between the vectors in a set. Symmetric, and positive definite. Take square roots of its eigenvalues and you get the singular values of $A$.
6. [Linear Independence](Linear_Independence): the only combination of the vectors that comes to zero is the trivial one, so they're independent. In matrix form: the rank equals the number of vectors, and this happens exactly when the columns are independent.
