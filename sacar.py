from pypdf import PdfWriter

# Cargar el PDF existente
writer = PdfWriter(clone_from=r"C:\Users\ccarrasco\Documents\Registro\firmar-voz-back\tmp\firmados\document.pdf")

# Eliminar todos los archivos adjuntos encontrados en el PDF
for attachment in writer.attachment_list:
  attachment.delete()

# Guardar el archivo limpio en un nuevo PDF
with open(r"C:\Users\ccarrasco\Documents\Registro\firmar-voz-back\tmp\firmados\document_sin_adjunto.pdf", "wb") as f:
  writer.write(f)
