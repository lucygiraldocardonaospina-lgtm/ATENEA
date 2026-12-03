# Unidad 03: Vectores, Rectas, Planos y Diagonalización

## Vectores en R2 y Operaciones Básicas
Un vector en el plano bidimensional R2 es un par ordenado v = (a, b) = ai + bj, donde a y b son sus componentes, el vector nulo es (0, 0) y los vectores canónicos son i = (1, 0) y j = (0, 1).
- Magnitud o norma: ||v|| = raíz cuadrada de (a^2 + b^2).
- Dirección y vector unitario: la dirección es el ángulo theta con el eje x positivo dado por tan(theta) = b / a. El vector unitario (magnitud 1) en la misma dirección es u = v / ||v||.
- Suma y escalamiento: u + v = (u1 + v1, u2 + v2) cumple la ley del paralelogramo y la desigualdad del triángulo ||u + v|| <= ||u|| + ||v||. Multiplicar por un escalar c cambia la magnitud por c e invierte la dirección si c < 0.

## Producto Punto, Ortogonalidad y Proyección en R2
El producto punto o escalar entre u = (u1, u2) y v = (v1, v2) es el número u · v = u1*v1 + u2*v2.
- Ángulo entre vectores: cos(theta) = (u · v) / (||u|| * ||v||).
- Ortogonalidad y paralelismo: dos vectores no nulos son ortogonales (perpendiculares) si y solo si u · v = 0, y son paralelos si u = k*v para algún escalar k.
- Proyección ortogonal: la proyección de u sobre v es proy_v(u) = ((u · v) / ||v||^2) * v.

## Vectores en R3 y Producto Cruz
En el espacio tridimensional R3, un vector es una terna ordenada v = (a, b, c) con vectores canónicos i = (1, 0, 0), j = (0, 1, 0) y k = (0, 0, 1), y magnitud ||v|| = raíz cuadrada de (a^2 + b^2 + c^2). Los ejes dividen R3 en 8 octantes y 3 planos coordenados (XY donde z=0, XZ donde y=0, YZ donde x=0).
- Producto cruz o vectorial: para u y v en R3, u x v se calcula mediante el determinante 3x3 con i, j, k y produce un vector normal (perpendicular) tanto a u como a v.
- Propiedades geométricas: u y v son paralelos si y solo si u x v = (0, 0, 0). El área del paralelogramo formado por u y v es ||u x v||, y el área del triángulo es ||u x v|| / 2.

## Rectas y Planos en R3
Una recta L en R3 queda definida por un punto P(x0, y0, z0) y un vector director v = (a, b, c):
- Ecuación vectorial: X = P + t*v.
- Ecuaciones paramétricas: x = x0 + a*t, y = y0 + b*t, z = z0 + c*t.
- Ecuaciones simétricas: (x - x0)/a = (y - y0)/b = (z - z0)/c (cuando a, b, c son distintos de cero).
- Dos rectas son paralelas si v1 = k*v2, coincidentes si además comparten un punto, y perpendiculares si v1 · v2 = 0.
- Un plano Pi queda definido por un punto P(x0, y0, z0) y un vector normal n = (a, b, c) ortogonal al plano. Su ecuación general es a*x + b*y + c*z = d, donde d = n · P.
- Distancias: la distancia de un punto Q a una recta L es D = ||PQ x v|| / ||v||, y de un punto Q(x0, y0, z0) a un plano es D = |a*x0 + b*y0 + c*z0 - d| / raíz cuadrada de (a^2 + b^2 + c^2).

## Valores y Vectores Propios
Para una matriz cuadrada A de tamaño n x n, un número lambda (real o complejo) es un valor propio (vap) si existe un vector no nulo v tal que A*v = lambda*v, donde v es su vector propio (vep) asociado.
- Ecuación característica: los valores propios se obtienen resolviendo p(lambda) = det(lambda*I - A) = 0. En matrices triangulares, los valores propios son los elementos de su diagonal principal.
- Espacio propio y multiplicidades: el conjunto E_lambda de soluciones de (lambda*I - A)*v = 0 es el espacio propio. La multiplicidad algebraica (ma) es el exponente del factor (lambda - lambda_i) en el polinomio característico, y la multiplicidad geométrica (mg) es la dimensión de E_lambda. Siempre se cumple 1 <= mg <= ma.

## Diagonalización de Matrices
Dos matrices A y B son semejantes si existe una matriz invertible C tal que B = C^(-1) * A * C, compartiendo el mismo polinomio característico y valores propios.
- Matriz diagonalizable: A es diagonalizable si es semejante a una matriz diagonal D, es decir, P^(-1) * A * P = D (o A = P * D * P^(-1)), donde las columnas de P son n vectores propios linealmente independientes y la diagonal de D contiene los valores propios correspondientes.
- Criterio de diagonalización: A es diagonalizable si y solo si para cada valor propio su multiplicidad geométrica es igual a su multiplicidad algebraica (mg = ma). Si tiene n valores propios distintos, siempre es diagonalizable.
- Potencias de una matriz: si A es diagonalizable, su potencia k-ésima se calcula como A^k = P * D^k * P^(-1).