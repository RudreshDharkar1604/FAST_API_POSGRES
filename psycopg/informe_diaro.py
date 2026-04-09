def obtener_tipo_de_informe(db):
    """
    Obtener los tipos de informe disponibles.
    """
  
    query = f"""
        SELECT catalogo_informe_id,descripcion,comentario,estado
        FROM catalogo_informe
    """ 
    result = db.fetch_all(query)
    return result
   