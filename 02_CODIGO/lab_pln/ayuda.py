"""Ayudas emergentes (tooltips) con la paleta del laboratorio.

Usa la librería tkinter-tooltip si está instalada; si no, el laboratorio
funciona igual, sólo sin las ayudas emergentes.
"""
try:
    from tktooltip import ToolTip as _ToolTip
except ImportError:  # instalación previa sin la dependencia
    _ToolTip = None

ESTILO = {"bg": "#101b33", "fg": "#ffffff", "padx": 8, "pady": 4, "width": 340}

if _ToolTip is not None:
    class _Ayuda(_ToolTip):
        """Igual que ToolTip, pero sin salirse por el borde derecho o inferior de la pantalla."""

        def _update_tooltip_coords(self, event):
            self.update_idletasks()
            ancho, alto = self.winfo_reqwidth(), self.winfo_reqheight()
            x = min(event.x_root + self.x_offset, self.winfo_screenwidth() - ancho - 4)
            y = event.y_root + self.y_offset
            if y + alto > self.winfo_screenheight() - 4:
                y = event.y_root - alto - self.y_offset
            self.geometry(f"+{max(0, x)}+{max(0, y)}")


def ayuda(widget, texto):
    """Muestra texto al dejar el puntero sobre el control. Devuelve el control."""
    if _ToolTip is not None and texto:
        _Ayuda(widget, msg=texto, delay=0.6, follow=False, refresh=60,
               parent_kwargs={"bg": "#302ab1", "padx": 1, "pady": 1}, **ESTILO)
    return widget
