import random
import time
import math
import os

# Calea către fișierul XML pe care îl citește C++
XML_PATH = "../core/xml/test_grid_data.xml"

def get_scenario_data(step):
    """
    Generează valori corelate bazate pe un pas de timp (step):
    - Load: crește spre seară.
    - Solar: maxim la prânz.
    - Price: explodează când cererea e mare și solarul e mic.
    """
    hour = step % 24
    
    # Simulare Consum (Load) în MW: curbă cu două vârfuri (ora 8 și ora 20)
    load = 5000 + 1500 * math.sin((hour - 6) * math.pi / 12) + random.uniform(0, 200)
    
    # Simulare Solar în MW: doar între orele 6 și 18
    if 6 <= hour <= 18:
        solar = 3000 * math.sin((hour - 6) * math.pi / 12) + random.uniform(0, 100)
    else:
        solar = 0
        
    # Simulare Preț în EUR: corelat cu deficitul de energie
    net_load = load - solar
    price = (net_load / 15) + random.uniform(-5, 5)
    
    return round(load, 2), round(solar, 2), round(price, 2)

def generate_complex_xml(total_steps):
    header = """<?xml version="1.0" encoding="UTF-8"?>
<Publication_MarketDocument xmlns="urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:0">
    <mRID>VOLTLOOK_STRESS_TEST</mRID>
    <TimeSeries>"""

    # Secțiunea pentru PREȚ (cea pe care o citește C++ acum)
    price_section = """
        <mRID>Price_Series</mRID>
        <Period>"""
    
    for i in range(1, total_steps + 1):
        _, _, price = get_scenario_data(i)
        price_section += f'\n            <Point><position>{i}</position><price.amount>{price}</price.amount></Point>'
    
    price_section += "\n        </Period>"

    # Secțiunea pentru CONSUM (Load) - Pentru viitoare extensii
    load_section = """
    </TimeSeries>
    <TimeSeries>
        <mRID>Load_Series</mRID>
        <Period>"""
    
    for i in range(1, total_steps + 1):
        load, _, _ = get_scenario_data(i)
        load_section += f'\n            <Point><position>{i}</position><quantity>{load}</quantity></Point>'
        
    load_section += "\n        </Period>"

    footer = """
    </TimeSeries>
</Publication_MarketDocument>"""

    # Scriem totul în fișier
    with open(XML_PATH, "w") as f:
        f.write(header + price_section + load_section + footer)

if __name__ == "__main__":
    current_size = 100
    print(f"🚀 Injector activ: actualizează {XML_PATH} la fiecare 5 secunde...")
    
    try:
        while True:
            # Creștem dimensiunea datelor pentru a testa scalabilitatea C++
            generate_complex_xml(current_size)
            print(f"[{time.strftime('%H:%M:%S')}] ✅ XML injectat cu {current_size} puncte pe 2 categorii.")
            
            current_size += 50  # Adăugăm date noi pentru stres-test
            if current_size > 5000: current_size = 100 # Resetăm dacă e prea mare
            
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n🛑 Injector oprit.")