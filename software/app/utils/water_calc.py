
def calculate_water(et0, kc, pot_surface_cm2, pot_volume_ml, soil_moisture, target_moisture=60):
    etc_mm = et0 * kc  # crop evapotranspiration (mm/day)
    # Convert mm × cm² → mL
    etc_ml = etc_mm * pot_surface_cm2 * 0.1  
    
    # Moisture deficit factor
    deficit = max(0, (target_moisture - soil_moisture) / 100)
    
    water_ml = etc_ml * (1 + deficit)  # add more if soil is drier
    # Don't exceed pot capacity
    return round(min(water_ml, pot_volume_ml), 2)
