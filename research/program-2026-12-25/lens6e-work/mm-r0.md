## Reading List: Linear Algebra

We go through six pages in order and multiply two matrices in the first one. Then we get to the SVD, where we look at the factorisation and its rank-1 approximations and check the reconstruction in Python. You need only school algebra, plus a little Python for the SVD example.

1. [Matrix Multiplication](Matrix_Multiplication): multiply two matrices entry by entry and compute a full product in the interactive stepper.
2. [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication): each entry of the product is $c_{ij} = \sum_k a_{ik} b_{kj}$, and here we go through five ways to compute the whole product. We can do it row by column, a column at a time, a row at a time, as a sum of outer products or in blocks. The product is associative and distributive, but in general it isn't commutative.
3. [Singular Value Decomposition](Singular_Value_Decomposition): we factorise a matrix as $A = U \Sigma V^T$ and then use rank-1 terms to get an approximation of $A$. A Python example checks the reconstruction.
4. [Outer Product](Outer_Product): the SVD's rank-1 terms. $A = \mathbf u \mathbf v^T$ is a matrix. Its entry $a_{ij} = u_i v_j$ is one element of $\mathbf u$ multiplied by one element of $\mathbf v$.
5. [Gram Matrices](Gram_Matrices): the matrix $G = A^T A$ contains the dot products between the vectors in a set. It's symmetric and positive definite, and its eigenvalues' square roots are the singular values of $A$.
6. [Linear Independence](Linear_Independence): if the only combination of the vectors that gives zero is the trivial one, they're independent. In matrix form: the columns are independent exactly when the rank equals the number of vectors.
