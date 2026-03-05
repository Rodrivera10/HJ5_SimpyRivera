import simpy                    # librería para simulación de eventos discretos
import random                   # para generar números aleatorios
import statistics               # para calcular promedio y desviación estándar
import matplotlib.pyplot as plt # para hacer las gráficas

# ── Parámetros base (comentado breve para que pueda comprenderse mejor yo) ───────────────
RANDOM_SEED            = 42    # semilla: garantiza mismos números aleatorios siempre
RAM_CAPACITY           = 100   # memoria RAM total de la computadora
CPU_CAPACITY           = 1     # número de procesadores (1 CPU)
INSTRUCCIONES_POR_CICLO = 3    # instrucciones que ejecuta el CPU por turno
INTERVALO              = 10    # cada cuánto llega un proceso nuevo (unidades de tiempo)

def proceso(env, nombre, RAM, CPU, memoria, instrucciones, tiempos):
    llegada = env.now                          # guardamos el tiempo en que llegó el proceso

    # ── Estado NEW: pedir memoria RAM ────────────────────────
    yield RAM.get(memoria)                     # espera hasta que haya memoria disponible
    
    # ── Estado READY / RUNNING: ejecutar instrucciones ───────
    while instrucciones > 0:                   # repite hasta que no queden instrucciones
        
        with CPU.request() as req:             # pide turno en el CPU
            yield req                          # espera hasta que el CPU esté libre
            yield env.timeout(1)               # usa el CPU por 1 unidad de tiempo
            instrucciones -= INSTRUCCIONES_POR_CICLO  # descuenta las instrucciones ejecutadas

        # ── Decidir qué pasa al salir del CPU ────────────────
        if instrucciones <= 0:                 # si ya no quedan instrucciones...
            break                              # ...sale del ciclo, va a TERMINATED

        azar = random.randint(1, 2)            # genera número al azar entre 1 y 2
        if azar == 1:                          # si salió 1...
            yield env.timeout(1)              # ...va a WAITING (simula operación I/O)
                                               # luego regresa automáticamente a READY
        # si azar == 2, simplemente regresa a READY (el while lo maneja solo)

    # ── Estado TERMINATED: liberar memoria ───────────────────
    RAM.put(memoria)                           # devuelve la memoria que usaba
    tiempos.append(env.now - llegada)          # registra cuánto tiempo estuvo en el sistema

def generador(env, num_procesos, intervalo, RAM, CPU, tiempos):
    
    for i in range(num_procesos):              # repite según cuántos procesos queremos crear
        
        memoria      = random.randint(1, 10)   # cada proceso pide memoria al azar (1 a 10)
        instrucciones = random.randint(1, 10)  # cada proceso tiene instrucciones al azar (1 a 10)
        
        # crea el proceso y lo lanza en la simulación
        env.process(proceso(env, i, RAM, CPU, memoria, instrucciones, tiempos))
        
        # espera un tiempo aleatorio antes de crear el siguiente proceso
        yield env.timeout(random.expovariate(1.0 / intervalo))

def correr_simulacion(num_procesos, intervalo, ram=RAM_CAPACITY, 
                      cpu_cap=CPU_CAPACITY, inst=INSTRUCCIONES_POR_CICLO):
    
    random.seed(RANDOM_SEED)                           # reinicia la semilla para resultados consistentes
    
    env = simpy.Environment()                          # crea el entorno de simulación
    RAM = simpy.Container(env, capacity=ram, init=ram) # crea la memoria RAM como contenedor
    CPU = simpy.Resource(env, capacity=cpu_cap)        # crea el CPU como recurso con cola
    
    tiempos = []                                       # lista vacía donde guardaremos los tiempos
    
    # lanza el generador de procesos dentro del entorno
    env.process(generador(env, num_procesos, intervalo, RAM, CPU, tiempos))
    
    env.run()                                          # ejecuta la simulación hasta que termine todo
    
    promedio = statistics.mean(tiempos)                # calcula el tiempo promedio
    desviacion = statistics.stdev(tiempos)             # calcula la desviación estándar
    
    return promedio, desviacion                        # devuelve ambos resultados

# ── Escenarios a probar ───────────────────────────────────────
num_procesos = [25, 50, 100, 150, 200]         # cantidades de procesos a simular
intervalos   = [10, 5, 1]                      # velocidades de llegada de procesos

# ── Tarea 1 y 2: variar procesos e intervalos ─────────────────
plt.figure(figsize=(10, 6))                    # crea una figura para la gráfica

for intervalo in intervalos:                   # repite para cada intervalo
    promedios = []                             # lista para guardar promedios de este intervalo
    
    for n in num_procesos:                     # repite para cada cantidad de procesos
        prom, desv = correr_simulacion(n, intervalo)   # corre la simulación
        promedios.append(prom)                         # guarda el promedio
        print(f"Procesos: {n} | Intervalo: {intervalo} | Promedio: {prom:.2f} | Desv: {desv:.2f}")
    
    plt.plot(num_procesos, promedios, marker='o', label=f"Intervalo {intervalo}")  # dibuja la línea

plt.title("Tiempo promedio vs Número de procesos")     # título de la gráfica
plt.xlabel("Número de procesos")                       # etiqueta eje X
plt.ylabel("Tiempo promedio en sistema")               # etiqueta eje Y
plt.legend()                                           # muestra la leyenda
plt.grid(True)                                         # muestra la cuadrícula
plt.savefig("grafica_intervalos.png")                  # guarda la gráfica como imagen
plt.show()                                             # muestra la gráfica en pantalla

# ── Tarea 3 y 4: probar estrategias para reducir tiempo ───────
estrategias = {
    "Base (RAM=100, CPU=1, inst=3)":      {"ram": 100, "cpu": 1, "inst": 3},  # configuración original
    "Más RAM (RAM=200, CPU=1, inst=3)":   {"ram": 200, "cpu": 1, "inst": 3},  # estrategia a: más memoria
    "CPU rápido (RAM=100, CPU=1, inst=6)":{"ram": 100, "cpu": 1, "inst": 6},  # estrategia b: CPU más rápido
    "2 CPUs (RAM=100, CPU=2, inst=3)":    {"ram": 100, "cpu": 2, "inst": 3},  # estrategia c: dos procesadores
}

for intervalo in intervalos:                           # repite para cada intervalo
    plt.figure(figsize=(10, 6))                        # crea una figura nueva por intervalo
    
    for nombre, config in estrategias.items():         # repite para cada estrategia
        promedios = []                                 # lista para guardar promedios
        
        for n in num_procesos:                         # repite para cada cantidad de procesos
            prom, desv = correr_simulacion(            # corre simulación con la configuración
                n, intervalo,
                ram=config["ram"],
                cpu_cap=config["cpu"],
                inst=config["inst"]
            )
            promedios.append(prom)                     # guarda el promedio
            print(f"{nombre} | Procesos: {n} | Intervalo: {intervalo} | Promedio: {prom:.2f}")
        
        plt.plot(num_procesos, promedios, marker='o', label=nombre)  # dibuja la línea

    plt.title(f"Estrategias de optimización — Intervalo {intervalo}") # título con intervalo
    plt.xlabel("Número de procesos")                   # etiqueta eje X
    plt.ylabel("Tiempo promedio en sistema")           # etiqueta eje Y
    plt.legend()                                       # muestra leyenda
    plt.grid(True)                                     # muestra cuadrícula
    plt.savefig(f"grafica_estrategia_intervalo{intervalo}.png")  # guarda imagen
    plt.show()                                         # muestra en pantalla

