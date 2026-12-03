---
titulo_libro: "Fundamentos de Programación Orientada a Objetos (POO)"
autores: ["José Armando Cueva Jiménez", "Lilia María Nieves Pizarro", "Carlos Alberto Jaramillo Fierro", "Richard Antonio Jiménez Arévalo"]
editorial: "Centro de Investigación y Desarrollo Ecuador (CIDE)"
anio_publicacion: 2025
isbn: "978-9942-699-07-7"
lenguaje_programacion: "Java"
paradigma: "Programación Orientada a Objetos (POO)"
proposito_documento: "Base de conocimiento estructurada y autocontenida para recuperación semántica mediante RAG (Retrieval-Augmented Generation)."
---

# Fundamentos de Programación Orientada a Objetos (POO)

## Resumen Ejecutivo y Metadatos del Documento
Este libro constituye una guía integral sobre los principios, arquitectura y aplicación práctica de la Programación Orientada a Objetos (POO) utilizando el lenguaje **Java**. Abarca desde la transición de la programación estructurada hacia el paradigma orientado a objetos, pasando por los cuatro pilares fundamentales (abstracción, encapsulamiento, herencia y polimorfismo), hasta temas avanzados de ingeniería de software como el manejo de excepciones, persistencia de datos mediante flujos de archivos y bases de datos relacionales con JDBC, pruebas unitarias con JUnit y principios de diseño SOLID.

---

## Capítulo 1: Introducción a la Programación Orientada a Objetos

### 1.1 Contexto y Definición de la POO
* **Contexto:** La Programación Orientada a Objetos (POO) es un paradigma de programación diseñado para abordar la complejidad del desarrollo de software moderno mediante la modelación de entidades del mundo real.
* **Definición:** Organiza el software en torno a **objetos** (unidades autocontenidas de datos y comportamiento) en lugar de funciones y lógica secuencial.
* **Ventajas frente a la Programación Estructurada:**
  * **Modularidad:** División del sistema en componentes independientes (clases).
  * **Reutilización de código:** Uso de herencia y composición para evitar duplicidad.
  * **Mantenibilidad y Escalabilidad:** Facilidad para modificar o ampliar partes del sistema sin afectar la arquitectura global.
  * **Seguridad de datos:** Protección del estado interno mediante encapsulamiento.
* **Palabras clave:** `paradigma de programación`, `programación estructurada vs POO`, `modularidad`, `reutilización`.

### 1.2 Conceptos Fundamentales: Clases, Objetos, Atributos y Métodos
* **Clase:** Plantilla, molde o plano abstracto que define la estructura (atributos) y el comportamiento (métodos) común a un conjunto de objetos. No ocupa memoria en tiempo de ejecución hasta ser instanciada (salvo miembros `static`).
* **Objeto:** Instancia concreta de una clase creada en tiempo de ejecución mediante el operador `new`. Posee identidad (dirección de memoria), estado (valores de sus atributos) y comportamiento (métodos).
* **Atributos (Variables de instancia):** Características o propiedades que definen el estado de un objeto.
* **Métodos:** Funciones definidas dentro de una clase que determinan las acciones o comportamientos que un objeto puede realizar.
* **Ejemplo técnico en Java:**
```java
public class Coche {
    // Atributos (Estado)
    private String marca;
    private int velocidad;

    // Método (Comportamiento)
    public void acelerar(int incremento) {
        this.velocidad += incremento;
    }
}
// Instanciación (Creación de objeto)
Coche miCoche = new Coche();
```

### 1.3 Constructores y Destructores
* **Constructor:** Método especial que se invoca automáticamente al instanciar un objeto con `new`. Tiene el mismo nombre que la clase y no posee tipo de retorno. Su función es inicializar los atributos del objeto.
  * *Constructor por defecto:* Sin parámetros; Java lo provee implícitamente si no se define ningún otro.
  * *Sobrecarga de constructores:* Múltiples constructores en la misma clase con diferente lista de parámetros.
* **Destructores y Recolección de Basura (Garbage Collection):** A diferencia de C++, Java no utiliza destructores manuales. La gestión de memoria es automática mediante el **Garbage Collector (GC)** de la JVM, que libera la memoria de objetos que ya no tienen referencias activas. (El método `finalize()` está obsoleto/deprecado en versiones modernas de Java).

---

## Capítulo 2: Los Pilares de la Programación Orientada a Objetos

### 2.1 Abstracción
* **Definición:** Proceso mental y técnico de identificar las características esenciales y comportamientos relevantes de una entidad del mundo real, ignorando los detalles internos irrelevantes para el contexto del problema.
* **Implementación en Java:** Se materializa mediante el diseño de clases, **clases abstractas** (`abstract class`) e **interfaces** (`interface`).
* **Palabras clave:** `abstracción`, `modelado`, `complejidad`, `entidades`.

### 2.2 Encapsulamiento y Modificadores de Acceso
* **Definición:** Mecanismo que agrupa datos (atributos) y métodos en una única unidad (clase), restringiendo el acceso directo al estado interno del objeto para garantizar la integridad de los datos.
* **Implementación:** Se logra declarando atributos como `private` y exponiendo acceso controlado mediante métodos públicos **Getters** (accesores) y **Setters** (mutadores) con validaciones.
* **Tabla de Modificadores de Acceso en Java:**

| Modificador | Misma Clase | Mismo Paquete | Subclase (Otro Paquete) | Mundo (Global) |
| :--- | :---: | :---: | :---: | :---: |
| `public` | Sí | Sí | Sí | Sí |
| `protected` | Sí | Sí | Sí | No |
| *default* (sin modificador) | Sí | Sí | No | No |
| `private` | Sí | No | No | No |

### 2.3 Herencia
* **Definición:** Mecanismo mediante el cual una clase nueva (**subclase** o clase hija) adquiere los atributos y métodos de una clase existente (**superclase** o clase padre), estableciendo una relación jerárquica de tipo **"es un" (IS-A)**.
* **Sintaxis en Java:** Se utiliza la palabra reservada `extends`. Java soporta **herencia simple** (una subclase solo puede heredar de una única superclase directa) para evitar el "problema del diamante", aunque permite herencia multinivel.
* **Palabras clave relacionadas:**
  * `super`: Referencia a la superclase inmediata; se usa para invocar el constructor padre (`super()`) o acceder a métodos/atributos sobrescritos.
  * `final`: Aplicado a una clase (`final class`), impide que sea heredada. Aplicado a un método, impide que sea sobrescrito.

### 2.4 Polimorfismo
* **Definición:** Capacidad de un objeto, referencia o método de adoptar múltiples formas y comportarse de manera distinta según el contexto o el tipo real del objeto en tiempo de ejecución.
* **Tipos de Polimorfismo en Java:**
  1. **Polimorfismo en Tiempo de Compilación (Estático) - Sobrecarga (`Overloading`):** Definir múltiples métodos en la misma clase con el mismo nombre pero distinta firma (diferente número, tipo u orden de parámetros).
  2. **Polimorfismo en Tiempo de Ejecución (Dinámico) - Sobrescritura (`Overriding`):** Una subclase proporciona una implementación específica para un método ya definido en su superclase, manteniendo exactamente la misma firma. Se recomienda usar la anotación `@Override`.
  3. **Polimorfismo de Subtipo (Enlace Dinámico):** Una variable de referencia de tipo superclase puede apuntar a instancias de cualquiera de sus subclases (`Animal a = new Perro();`).

---

## Capítulo 3: Clases Abstractas, Interfaces y Relaciones entre Clases

### 3.1 Clases Abstractas vs. Interfaces
* **Clase Abstracta (`abstract class`):**
  * No puede ser instanciada directamente.
  * Puede contener tanto **métodos abstractos** (sin cuerpo, terminados en `;`) como **métodos concretos** (con implementación).
  * Puede tener atributos de instancia, constructores y cualquier modificador de acceso.
  * Se hereda mediante `extends`.
* **Interfaz (`interface`):**
  * Contrato puro de comportamiento que especifica *qué* debe hacer una clase, pero no *cómo*.
  * Sus métodos son implícitamente `public abstract` (salvo métodos `default` y `static` introducidos desde Java 8, y `private` desde Java 9).
  * Sus atributos son implícitamente constantes (`public static final`).
  * Una clase puede implementar múltiples interfaces mediante `implements` (simulando herencia múltiple de tipo).

### 3.2 Relaciones Estructurales entre Clases (UML y Código)
* **Asociación:** Relación estructural general entre dos clases independientes que interactúan entre sí (ej. `Profesor` enseña a `Estudiante`).
* **Agregación (Relación "tiene un" débil):** Relación todo-parte donde las partes pueden existir independientemente del todo. Si se destruye el contenedor, los componentes sobreviven (ej. `Departamento` contiene objetos `Profesor`).
* **Composición (Relación "tiene un" fuerte):** Relación todo-parte con dependencia de ciclo de vida. Las partes se crean dentro del todo y se destruyen si el todo deja de existir (ej. `Casa` contiene objetos `Habitacion`).
* **Dependencia (Relación "usa un"):** Relación temporal donde una clase utiliza a otra como parámetro de un método o variable local sin almacenarla como atributo.

---

## Capítulo 4: Estructuras de Datos Avanzadas y Colecciones (Java Collections Framework)

### 4.1 Arreglos Estáticos vs. Colecciones Dinámicas
* **Arreglos (`Arrays`):** Estructuras de tamaño fijo en memoria contigua que almacenan tipos primitivos u objetos homogéneos (`int[] numeros = new int[5];`).
* **Java Collections Framework (JCF):** Arquitectura unificada en el paquete `java.util` para almacenar y manipular grupos dinámicos de objetos. Utiliza **Genéricos (`<T>`)** para garantizar seguridad de tipos en tiempo de compilación (`Type Safety`) y evitar conversiones explícitas (`casting`).

### 4.2 Jerarquía Principal de Colecciones
1. **`List<E>` (Listas):** Colecciones ordenadas que permiten elementos duplicados y acceso posicional por índice.
   * `ArrayList`: Basado en arreglo dinámico; rápido para acceso aleatorio (`get`), lento para inserciones/eliminaciones intermedias.
   * `LinkedList`: Lista doblemente enlazada; rápida para inserciones/eliminaciones en extremos o medio, lenta para acceso aleatorio.
2. **`Set<E>` (Conjuntos):** Colecciones que **no permiten elementos duplicados** (se basan en los métodos `equals()` y `hashCode()`).
   * `HashSet`: Almacenamiento mediante tabla hash; sin orden garantizado, rendimiento constante $O(1)$.
   * `TreeSet`: Almacenamiento en árbol rojo-negro; mantiene los elementos ordenados de forma natural o mediante un `Comparator`.
3. **`Queue<E>` (Colas):** Estructuras diseñadas para procesamiento secuencial, típicamente **FIFO** (*First-In, First-Out*), implementadas por `LinkedList` o `PriorityQueue`.
4. **`Map<K, V>` (Mapas/Diccionarios):** No hereda de `Collection`, pero forma parte del framework. Almacena pares **clave-valor** donde las claves son únicas.
   * `HashMap`: Tabla hash sin orden de claves, permite una clave `null`.
   * `TreeMap`: Mapa ordenado por sus claves.

---

## Capítulo 5: Manejo de Excepciones y Control de Errores

### 5.1 Jerarquía de Errores en Java (`Throwable`)
* **`Error`:** Problemas graves del entorno de ejecución (JVM) de los cuales la aplicación no debe intentar recuperarse (ej. `OutOfMemoryError`, `StackOverflowError`).
* **`Exception`:** Condiciones anómalas que la aplicación puede capturar y manejar:
  * **Excepciones Verificadas (*Checked Exceptions*):** Heredan de `Exception` (excluyendo `RuntimeException`). El compilador obliga a manejarlas con `try-catch` o declararlas con `throws` (ej. `IOException`, `SQLException`).
  * **Excepciones No Verificadas (*Unchecked Exceptions*):** Heredan de `RuntimeException`. Suelen deberse a errores de lógica del programador (ej. `NullPointerException`, `ArithmeticException`, `ArrayIndexOutOfBoundsException`).

### 5.2 Sintaxis de Control y Excepciones Personalizadas
* **Bloques de control:**
  * `try`: Envuelve el código susceptible de lanzar una excepción.
  * `catch (TipoExcepcion e)`: Captura y procesa la excepción ocurrida.
  * `finally`: Bloque opcional que se ejecuta **siempre** (haya o no excepción), ideal para liberar recursos.
  * `try-with-resources`: Sintaxis moderna (`try (Recurso r = ...)`) que cierra automáticamente objetos que implementan la interfaz `AutoCloseable`.
* **Palabras clave de lanzamiento:**
  * `throw`: Lanza explícitamente una instancia de excepción dentro de un método.
  * `throws`: Declara en la firma del método las excepciones verificadas que este puede propagar.
* **Excepciones Personalizadas:** Se crean extendiendo de `Exception` (para verificadas) o `RuntimeException` (para no verificadas).

---

## Capítulo 6: Persistencia de Datos: Archivos y Bases de Datos (JDBC)

### 6.1 Manejo de Archivos y Flujos (Java I/O)
* **Flujos de Bytes (`InputStream` / `OutputStream`):** Para lectura/escritura de datos binarios (imágenes, ejecutables, archivos serializados). Clases comunes: `FileInputStream`, `FileOutputStream`.
* **Flujos de Caracteres (`Reader` / `Writer`):** Para texto plano con soporte de codificación de caracteres. Clases comunes: `FileReader`, `FileWriter`, `BufferedReader`, `BufferedWriter` (optimizan rendimiento mediante búfer en memoria).
* **Serialización de Objetos:** Proceso de convertir el estado de un objeto en una secuencia de bytes para guardarlo en archivo o transmitirlo por red. Requiere que la clase implemente la interfaz marcadora `java.io.Serializable` y utilice `ObjectOutputStream` / `ObjectInputStream`.

### 6.2 Conectividad con Bases de Datos Relacionales (JDBC)
* **Definición:** *Java Database Connectivity (JDBC)* es la API estándar de Java (`java.sql`) para interactuar con sistemas gestores de bases de datos relacionales (MySQL, PostgreSQL, Oracle, SQLite) mediante SQL.
* **Flujo estándar de conexión y ejecución JDBC:**
  1. **Establecer conexión:** Obtener un objeto `Connection` mediante `DriverManager.getConnection(url, usuario, password)`.
  2. **Crear sentencia:** Utilizar `PreparedStatement` (preferible sobre `Statement` porque precompila el SQL y previene ataques de **Inyección SQL**).
  3. **Ejecutar consulta:**
     * `executeQuery()`: Para consultas `SELECT`, retorna un objeto `ResultSet` que se recorre con `rs.next()`.
     * `executeUpdate()`: Para sentencias DML (`INSERT`, `UPDATE`, `DELETE`), retorna el número de filas afectadas (`int`).
  4. **Cerrar recursos:** Liberar `ResultSet`, `PreparedStatement` y `Connection` (preferiblemente con `try-with-resources`).

---

## Capítulo 7: Buenas Prácticas, Principios SOLID y Pruebas Unitarias

### 7.1 Principios SOLID de Diseño Orientado a Objetos
Conjunto de cinco principios fundamentales para crear software comprensible, flexible y mantenible:
1. **S - Single Responsibility Principle (Principio de Responsabilidad Única):** Una clase debe tener una única razón para cambiar; debe encargarse de una sola tarea o responsabilidad.
2. **O - Open/Closed Principle (Principio Abierto/Cerrado):** Las entidades de software (clases, módulos) deben estar **abiertas para su extensión**, pero **cerradas para su modificación** (logrado mediante interfaces y polimorfismo).
3. **L - Liskov Substitution Principle (Principio de Sustitución de Liskov):** Los objetos de una subclase deben poder reemplazar a los objetos de su superclase sin alterar el comportamiento correcto del programa.
4. **I - Interface Segregation Principle (Principio de Segregación de Interfaces):** Es preferible tener muchas interfaces específicas y pequeñas que una única interfaz general y monolítica; los clientes no deben verse obligados a depender de métodos que no utilizan.
5. **D - Dependency Inversion Principle (Principio de Inversión de Dependencias):** Los módulos de alto nivel no deben depender de módulos de bajo nivel; ambos deben depender de abstracciones (interfaces).

### 7.2 Pruebas Unitarias con JUnit
* **Definición:** Pruebas automatizadas que verifican el correcto funcionamiento de unidades individuales de código (métodos y clases) de forma aislada.
* **Framework JUnit (JUnit 5):**
  * `@Test`: Marca un método como caso de prueba ejecutable.
  * `@BeforeEach` / `@AfterEach`: Ejecutan configuración o limpieza antes/después de cada prueba.
  * **Aserciones (`Assertions`):** Métodos estáticos para validar resultados esperados frente a obtenidos: `assertEquals(esperado, actual)`, `assertTrue(condicion)`, `assertNotNull(objeto)`, `assertThrows(ClaseExcepcion.class, () -> ...)`.

---

## Glosario Técnico Rápido para Recuperación Directa
* **Casting (Conversión de tipos):** Transformación de una referencia de objeto de un tipo a otro dentro de una jerarquía de herencia (*Upcasting*: subclase a superclase, implícito; *Downcasting*: superclase a subclase, explícito).
* **Cohesión:** Grado en que los elementos dentro de una misma clase pertenecen juntos y cumplen un propósito único (se busca *alta cohesión*).
* **Acoplamiento:** Grado de interdependencia entre dos o más clases (se busca *bajo acoplamiento*).
* **JVM (Java Virtual Machine):** Máquina virtual que ejecuta el *bytecode* de Java (`.class`), proporcionando portabilidad multiplataforma y gestión automática de memoria.
* **Firma de un método:** Combinación del nombre del método y la lista ordenada de tipos de sus parámetros (no incluye el tipo de retorno).