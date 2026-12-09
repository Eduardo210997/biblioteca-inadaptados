// Biblioteca Inadaptados: front sin build. Habla con la API solo con rutas relativas
// y solo con lo que dice docs/contrato-api.md.
'use strict';

const LLAVE_TOKEN = 'access_token';
const POR_PAGINA = 10;

const estado = {
  pagina_catalogo: 1,
  autor_filtro: '',
  pagina_panel: 1,
  libros_panel: [],
  libro_editando: null,   // id del libro que se edita, o null si es alta
  libro_a_borrar: null,   // {id, nombre}
  aviso_vencida: '',      // detail del 401 que mandó a iniciar sesión
  toast: '',
};

const $ = (id) => document.getElementById(id);

// ---------------------------------------------------------------- API

function leer_token() { return sessionStorage.getItem(LLAVE_TOKEN); }
function hay_sesion() { return !!leer_token(); }

// Hace la petición y devuelve {estado, cuerpo}. Si no hay conexión lanza ErrorDeRed.
class ErrorDeRed extends Error {}

async function pedir(ruta, opciones = {}) {
  let respuesta;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch (error) {
    throw new ErrorDeRed('No hay conexión con la API. Revisa que el servidor esté encendido.');
  }
  let cuerpo = null;
  if (respuesta.status !== 204) {
    try { cuerpo = await respuesta.json(); } catch (error) { cuerpo = null; }
  }
  return { estado: respuesta.status, cuerpo: cuerpo };
}

// Rutas con candado: agrega el token y, si la API responde 401, regresa a iniciar sesión.
async function pedir_con_token(ruta, opciones = {}) {
  const encabezados = Object.assign({}, opciones.headers, { Authorization: 'Bearer ' + leer_token() });
  const resultado = await pedir(ruta, Object.assign({}, opciones, { headers: encabezados }));
  if (resultado.estado === 401) {
    sesion_vencida(texto_de_error(resultado));
    return null;
  }
  return resultado;
}

// El texto que trae {"detail": ...}: en 400, 401, 404 y 409 es un texto; en 422 una lista.
function texto_de_error(resultado) {
  const detalle = resultado.cuerpo && resultado.cuerpo.detail;
  if (typeof detalle === 'string') return detalle;
  if (Array.isArray(detalle)) return detalle.map((e) => e.msg).join(' · ');
  return 'La API respondió con el código ' + resultado.estado + '.';
}

function mensaje_de_excepcion(error) {
  return error instanceof ErrorDeRed ? error.message : 'Ocurrió un error inesperado: ' + error.message;
}

// Traduce cada error 422 al campo donde ocurrió. loc dice el campo; type elige el mensaje.
const CAMPO_DE_LOC = { nombre: 'nombre', autor_id: 'autor', editorial_id: 'editorial', username: 'correo', password: 'password' };
const FALTA = {
  nombre: 'Escribe el nombre del libro.', autor: 'Elige un autor.', editorial: 'Elige una editorial.',
  correo: 'Escribe tu correo.', password: 'Escribe tu contraseña.',
};

function errores_422(detalle) {
  const errores = {};
  detalle.forEach((e) => {
    const campo = CAMPO_DE_LOC[e.loc[e.loc.length - 1]] || 'general';
    let mensaje;
    if (e.type === 'missing') mensaje = FALTA[campo] || 'Este dato es obligatorio.';
    else if (e.type === 'string_too_short') mensaje = FALTA[campo] || 'Este dato no puede ir vacío.';
    else if (e.type === 'string_too_long') mensaje = 'El nombre puede tener hasta 200 caracteres.';
    else if (e.type === 'value_error') mensaje = e.msg.replace(/^Value error, /, '') + '.';
    else if (e.type === 'greater_than_equal' && campo === 'autor') mensaje = 'Elige un autor de la lista.';
    else if (e.type === 'greater_than_equal' && campo === 'editorial') mensaje = 'Elige una editorial de la lista.';
    else mensaje = e.msg;
    if (!errores[campo]) errores[campo] = mensaje;
  });
  return errores;
}

// ---------------------------------------------------------------- Autores y editoriales

let catalogos = null;  // {autores: Map, editoriales: Map}; se pide una vez

async function cargar_catalogos() {
  if (catalogos) return catalogos;
  const [autores, editoriales] = await Promise.all([pedir('/autores'), pedir('/editoriales')]);
  if (autores.estado !== 200) throw new Error(texto_de_error(autores));
  if (editoriales.estado !== 200) throw new Error(texto_de_error(editoriales));
  catalogos = {
    autores: new Map(autores.cuerpo.map((a) => [a.id, a.nombre])),
    editoriales: new Map(editoriales.cuerpo.map((e) => [e.id, e.nombre])),
  };
  llenar_select($('f-autor'), catalogos.autores, estado.autor_filtro);
  llenar_select($('b-autor'), catalogos.autores, '');
  llenar_select($('b-editorial'), catalogos.editoriales, '');
  return catalogos;
}

function llenar_select(select, mapa, valor) {
  const primera = select.options[0];
  select.replaceChildren(primera);
  mapa.forEach((nombre, id) => select.add(new Option(nombre, String(id))));
  select.value = valor;
}

function nombre_autor(id) { return (catalogos && catalogos.autores.get(id)) || '—'; }
function nombre_editorial(id) { return (catalogos && catalogos.editoriales.get(id)) || '—'; }

// ---------------------------------------------------------------- Utilidades de vista

function mostrar(id, visible) { $(id).hidden = !visible; }

function poner_error_campo(control_id, error_id, mensaje) {
  const control = $(control_id);
  const error = $(error_id);
  error.textContent = mensaje || '';
  error.hidden = !mensaje;
  control.setAttribute('aria-invalid', mensaje ? 'true' : 'false');
}

function poner_aviso(contenedor_id, texto_id, mensaje) {
  $(texto_id).textContent = mensaje || '';
  mostrar(contenedor_id, !!mensaje);
}

function ocupado(boton, si) {
  boton.disabled = si;
  boton.setAttribute('aria-busy', si ? 'true' : 'false');
}

function elemento(etiqueta, clase, texto) {
  const nodo = document.createElement(etiqueta);
  if (clase) nodo.className = clase;
  if (texto !== undefined) nodo.textContent = texto;
  return nodo;
}

function icono(nombre, tamano) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'icono');
  svg.setAttribute('width', tamano);
  svg.setAttribute('height', tamano);
  svg.setAttribute('aria-hidden', 'true');
  const uso = document.createElementNS('http://www.w3.org/2000/svg', 'use');
  uso.setAttribute('href', '#' + nombre);
  svg.appendChild(uso);
  return svg;
}

// ---------------------------------------------------------------- Navegación

function ir(ruta) {
  if (location.hash === ruta) mostrar_ruta();
  else location.hash = ruta;
}

function mostrar_ruta() {
  const ruta = location.hash.replace(/^#/, '') || '/';
  const detalle = /^\/libros\/(.+)$/.exec(ruta);
  let vista = 'catalogo';
  if (detalle) vista = 'detalle';
  else if (ruta === '/login') vista = 'login';
  else if (ruta === '/panel') vista = hay_sesion() ? 'panel' : 'login';

  if (vista !== 'login') estado.aviso_vencida = '';
  ['catalogo', 'detalle', 'login', 'panel'].forEach((v) => mostrar('v-' + v, v === vista));
  pintar_cabecera(vista);
  window.scrollTo(0, 0);

  if (vista === 'catalogo') cargar_catalogo();
  else if (vista === 'detalle') cargar_detalle(decodeURIComponent(detalle[1]));
  else if (vista === 'login') preparar_login();
  else cargar_panel();
}

function pintar_cabecera(vista) {
  const sesion = hay_sesion();
  mostrar('nav-panel', sesion);
  mostrar('cerrar-sesion', sesion);
  mostrar('nav-login', !sesion);
  const marcar = (id, si) => (si ? $(id).setAttribute('aria-current', 'page') : $(id).removeAttribute('aria-current'));
  marcar('nav-catalogo', vista === 'catalogo' || vista === 'detalle');
  marcar('nav-panel', vista === 'panel');
  marcar('nav-login', vista === 'login');
}

function sesion_vencida(detalle) {
  sessionStorage.removeItem(LLAVE_TOKEN);
  if ($('dlg').open) $('dlg').close();
  estado.toast = '';
  ir('#/login');
  estado.aviso_vencida = detalle || 'Token inválido o vencido';
  pintar_aviso_vencida();
}

// ---------------------------------------------------------------- Catálogo

let turno_catalogo = 0;  // descarta respuestas viejas si el usuario cambia de página rápido

async function cargar_catalogo() {
  const turno = ++turno_catalogo;
  ['c-lista', 'c-vacio', 'c-filtro-vacio', 'c-sin-res', 'c-paginas', 'c-error'].forEach((id) => mostrar(id, false));
  mostrar('c-cargando', true);

  const parametros = new URLSearchParams({ skip: (estado.pagina_catalogo - 1) * POR_PAGINA, limit: POR_PAGINA });
  if (estado.autor_filtro) parametros.set('autor_id', estado.autor_filtro);

  let libros;
  try {
    const [, resultado] = await Promise.all([cargar_catalogos(), pedir('/libros?' + parametros)]);
    if (turno !== turno_catalogo) return;
    if (resultado.estado !== 200) throw new Error(texto_de_error(resultado));
    libros = resultado.cuerpo;
  } catch (error) {
    if (turno !== turno_catalogo) return;
    mostrar('c-cargando', false);
    poner_aviso('c-error', 'c-error-texto', error.message);
    return;
  }

  mostrar('c-cargando', false);
  const pagina = estado.pagina_catalogo;

  if (libros.length === 0) {
    if (pagina > 1) {
      $('c-sin-res-pagina').textContent = pagina;
      $('c-volver-pagina').textContent = pagina - 1;
      mostrar('c-sin-res', true);
      pintar_paginacion(pagina, false);
    } else if (estado.autor_filtro) {
      $('c-filtro-nombre').textContent = nombre_autor(Number(estado.autor_filtro));
      mostrar('c-filtro-vacio', true);
    } else {
      mostrar('c-vacio', true);
    }
    return;
  }

  const lista = $('c-lista');
  lista.replaceChildren(...libros.map((libro) => {
    const enlace = elemento('a', 'tarjeta-libro');
    enlace.href = '#/libros/' + libro.id;
    enlace.append(
      elemento('span', 'tarjeta-nombre', libro.nombre),
      elemento('span', 'tarjeta-autor', nombre_autor(libro.autor_id)),
      elemento('span', 'tarjeta-editorial', nombre_editorial(libro.editorial_id)),
    );
    const item = elemento('li');
    item.appendChild(enlace);
    return item;
  }));
  mostrar('c-lista', true);
  // La API no dice cuántos libros hay: si llegaron menos de 10, no hay página siguiente.
  pintar_paginacion(pagina, libros.length === POR_PAGINA);
}

function pintar_paginacion(pagina, hay_siguiente) {
  $('c-pagina').textContent = pagina;
  $('c-anterior').disabled = pagina <= 1;
  $('c-siguiente').disabled = !hay_siguiente;
  mostrar('c-paginas', true);
}

function cambiar_pagina_catalogo(nueva) {
  estado.pagina_catalogo = Math.max(1, nueva);
  cargar_catalogo();
}

// ---------------------------------------------------------------- Detalle

let libro_detalle = null;

async function cargar_detalle(libro_id) {
  libro_detalle = null;
  ['d-libro', 'd-404', 'd-error'].forEach((id) => mostrar(id, false));
  mostrar('d-cargando', true);
  try {
    const [, resultado] = await Promise.all([cargar_catalogos(), pedir('/libros/' + encodeURIComponent(libro_id))]);
    mostrar('d-cargando', false);
    if (resultado.estado === 200) {
      libro_detalle = resultado.cuerpo;
      $('d-id').textContent = libro_detalle.id;
      $('t-libro').textContent = libro_detalle.nombre;
      $('d-autor').textContent = nombre_autor(libro_detalle.autor_id);
      $('d-editorial').textContent = nombre_editorial(libro_detalle.editorial_id);
      mostrar('d-editar', hay_sesion());
      mostrar('d-libro', true);
    } else if (resultado.estado === 404 || resultado.estado === 422) {
      // 404: no existe; 422: el id ni siquiera es un número.
      $('d-404-texto').textContent = resultado.estado === 404 ? texto_de_error(resultado) + '.' : 'El id «' + libro_id + '» no es un número.';
      mostrar('d-404', true);
    } else {
      poner_aviso('d-error', 'd-error-texto', texto_de_error(resultado));
    }
  } catch (error) {
    mostrar('d-cargando', false);
    poner_aviso('d-error', 'd-error-texto', error.message);
  }
}

// ---------------------------------------------------------------- Iniciar sesión

function preparar_login() {
  limpiar_errores_login();
  $('l-pass').value = '';
  pintar_aviso_vencida();
}

function pintar_aviso_vencida() {
  $('l-aviso-detalle').textContent = estado.aviso_vencida;
  mostrar('l-aviso', !!estado.aviso_vencida);
}

function limpiar_errores_login() {
  poner_aviso('l-error', 'l-error-texto', '');
  poner_error_campo('l-correo', 'e-correo', '');
  poner_error_campo('l-pass', 'e-pass', '');
}

async function entrar(evento) {
  evento.preventDefault();
  limpiar_errores_login();
  const correo = $('l-correo').value.trim();
  const contrasena = $('l-pass').value;

  // Formulario application/x-www-form-urlencoded. Un campo vacío no se manda, para que la API
  // conteste 422 "missing" en ese campo.
  const formulario = new URLSearchParams();
  if (correo) formulario.set('username', correo);
  if (contrasena) formulario.set('password', contrasena);

  const boton = $('l-entrar');
  ocupado(boton, true);
  try {
    const resultado = await pedir('/login', { method: 'POST', body: formulario });
    if (resultado.estado === 200) {
      sessionStorage.setItem(LLAVE_TOKEN, resultado.cuerpo.access_token);
      estado.aviso_vencida = '';
      $('l-pass').value = '';
      ir('#/panel');
    } else if (resultado.estado === 422) {
      const errores = errores_422(resultado.cuerpo.detail);
      poner_error_campo('l-correo', 'e-correo', errores.correo);
      poner_error_campo('l-pass', 'e-pass', errores.password);
      if (errores.general) poner_aviso('l-error', 'l-error-texto', errores.general);
    } else {
      // 401: "Correo o contraseña incorrecta", tal cual lo manda la API.
      poner_aviso('l-error', 'l-error-texto', texto_de_error(resultado));
      $('l-correo').setAttribute('aria-invalid', 'true');
      $('l-pass').setAttribute('aria-invalid', 'true');
      $('l-pass').value = '';
    }
  } catch (error) {
    poner_aviso('l-error', 'l-error-texto', mensaje_de_excepcion(error));
  } finally {
    ocupado(boton, false);
  }
}

function cerrar_sesion() {
  // La API no tiene ruta para cerrar sesión: basta con olvidar el token.
  sessionStorage.removeItem(LLAVE_TOKEN);
  estado.libro_editando = null;
  estado.toast = '';
  ir('#/');
}

// ---------------------------------------------------------------- Panel

async function cargar_panel() {
  pintar_toast();
  mostrar('p-error', false);
  const filas = $('p-filas');
  const parametros = new URLSearchParams({ skip: (estado.pagina_panel - 1) * POR_PAGINA, limit: POR_PAGINA });
  try {
    const [, resultado] = await Promise.all([cargar_catalogos(), pedir('/libros?' + parametros)]);
    if (resultado.estado !== 200) throw new Error(texto_de_error(resultado));
    if (resultado.cuerpo.length === 0 && estado.pagina_panel > 1) {
      estado.pagina_panel -= 1;   // la página quedó vacía (p. ej. tras una baja): regresa una
      return cargar_panel();
    }
    estado.libros_panel = resultado.cuerpo;
  } catch (error) {
    estado.libros_panel = [];
    filas.replaceChildren();
    poner_aviso('p-error', 'p-error-texto', error.message);
    pintar_paginas_panel();
    return;
  }
  pintar_tabla();
  pintar_paginas_panel();
  pintar_formulario();
}

function pintar_tabla() {
  const filas = $('p-filas');
  if (estado.libros_panel.length === 0) {
    const celda = elemento('td', 'celda-vacia', 'Todavía no hay libros registrados.');
    celda.colSpan = 4;
    const fila = elemento('tr');
    fila.appendChild(celda);
    filas.replaceChildren(fila);
    return;
  }
  filas.replaceChildren(...estado.libros_panel.map((libro) => {
    const fila = elemento('tr', libro.id === estado.libro_editando ? 'editando' : '');
    const editar = elemento('button', 'boton-chico');
    editar.type = 'button';
    editar.setAttribute('aria-label', 'Editar ' + libro.nombre);
    editar.append(icono('i-lapiz', 15), 'Editar');
    editar.addEventListener('click', () => editar_libro(libro));

    const baja = elemento('button', 'boton-chico rojo');
    baja.type = 'button';
    baja.setAttribute('aria-label', 'Dar de baja ' + libro.nombre);
    baja.append(icono('i-basura', 15), 'Dar de baja');
    baja.addEventListener('click', () => abrir_dialogo(libro));

    const acciones = elemento('div', 'acciones-fila');
    acciones.append(editar, baja);
    const celda_acciones = elemento('td', 'celda-acciones');
    celda_acciones.appendChild(acciones);

    fila.append(
      elemento('td', '', libro.nombre),
      elemento('td', '', nombre_autor(libro.autor_id)),
      elemento('td', '', nombre_editorial(libro.editorial_id)),
      celda_acciones,
    );
    return fila;
  }));
}

function pintar_paginas_panel() {
  $('p-pagina').textContent = estado.pagina_panel;
  $('p-anterior').disabled = estado.pagina_panel <= 1;
  $('p-siguiente').disabled = estado.libros_panel.length < POR_PAGINA;
}

function pintar_toast() {
  poner_aviso('p-toast', 'p-toast-texto', estado.toast);
}

function avisar(texto) {
  estado.toast = texto;
  pintar_toast();
}

function pintar_formulario() {
  const editando = estado.libro_editando !== null;
  $('t-form').textContent = editando ? 'Editar libro' : 'Dar de alta un libro';
  $('b-guardar').textContent = editando ? 'Guardar cambios' : 'Dar de alta';
  mostrar('b-cancelar', editando);
  pintar_contador();
}

function pintar_contador() {
  const largo = $('b-nombre').value.length;
  $('b-contador').textContent = largo + '/200';
  $('b-contador').classList.toggle('excedido', largo > 200);
}

function limpiar_errores_libro() {
  poner_aviso('b-error', 'b-error-texto', '');
  poner_error_campo('b-nombre', 'e-nombre', '');
  poner_error_campo('b-autor', 'e-autor', '');
  poner_error_campo('b-editorial', 'e-editorial', '');
}

function formulario_nuevo() {
  estado.libro_editando = null;
  $('form-libro').reset();
  limpiar_errores_libro();
  pintar_formulario();
  pintar_tabla();
}

function editar_libro(libro) {
  estado.libro_editando = libro.id;
  $('b-nombre').value = libro.nombre;
  $('b-autor').value = String(libro.autor_id);
  $('b-editorial').value = String(libro.editorial_id);
  limpiar_errores_libro();
  avisar('');
  pintar_formulario();
  pintar_tabla();
  $('b-nombre').focus();
}

async function guardar_libro(evento) {
  evento.preventDefault();
  limpiar_errores_libro();
  avisar('');

  // JSON completo; un select sin elegir no se manda, para que la API conteste 422 "missing".
  const datos = { nombre: $('b-nombre').value };
  if ($('b-autor').value) datos.autor_id = Number($('b-autor').value);
  if ($('b-editorial').value) datos.editorial_id = Number($('b-editorial').value);

  const id = estado.libro_editando;
  const boton = $('b-guardar');
  ocupado(boton, true);
  try {
    const resultado = await pedir_con_token(id === null ? '/libros' : '/libros/' + id, {
      method: id === null ? 'POST' : 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(datos),
    });
    if (resultado === null) return;  // 401: ya se fue a iniciar sesión

    if (resultado.estado === 201 || resultado.estado === 200) {
      const libro = resultado.cuerpo;
      formulario_nuevo();
      avisar(id === null ? 'Se dio de alta «' + libro.nombre + '».' : 'Se guardaron los cambios de «' + libro.nombre + '».');
      await cargar_panel();
    } else if (resultado.estado === 422) {
      const errores = errores_422(resultado.cuerpo.detail);
      poner_error_campo('b-nombre', 'e-nombre', errores.nombre);
      poner_error_campo('b-autor', 'e-autor', errores.autor);
      poner_error_campo('b-editorial', 'e-editorial', errores.editorial);
      if (errores.general) poner_aviso('b-error', 'b-error-texto', errores.general);
    } else if (resultado.estado === 400) {
      // "No existe un autor con ese id: 999" o "No existe una editorial con ese id: 999"
      const detalle = texto_de_error(resultado);
      if (detalle.includes('autor')) poner_error_campo('b-autor', 'e-autor', detalle);
      else if (detalle.includes('editorial')) poner_error_campo('b-editorial', 'e-editorial', detalle);
      else poner_aviso('b-error', 'b-error-texto', detalle);
    } else if (resultado.estado === 404) {
      // "No existe un libro con id 999999": alguien más lo dio de baja mientras se editaba.
      estado.libro_editando = null;
      pintar_formulario();
      poner_aviso('b-error', 'b-error-texto', texto_de_error(resultado) + '. Lo quitamos de la lista; puedes darlo de alta de nuevo.');
      await cargar_panel();
    } else {
      poner_aviso('b-error', 'b-error-texto', texto_de_error(resultado));
    }
  } catch (error) {
    poner_aviso('b-error', 'b-error-texto', mensaje_de_excepcion(error));
  } finally {
    ocupado(boton, false);
  }
}

// ---------------------------------------------------------------- Dar de baja

function abrir_dialogo(libro) {
  estado.libro_a_borrar = { id: libro.id, nombre: libro.nombre };
  avisar('');
  document.querySelectorAll('.dlg-nombre').forEach((n) => { n.textContent = libro.nombre; });
  mostrar('dlg-pregunta', true);
  mostrar('dlg-409', false);
  mostrar('dlg-404', false);
  poner_aviso('dlg-error', 'dlg-error-texto', '');
  $('dlg').showModal();
}

function cantidad_de_prestamos(detalle) {
  const encontrado = /tiene (\d+) pr/.exec(detalle);
  const n = encontrado ? Number(encontrado[1]) : 0;
  return n === 1 ? '1 préstamo' : n > 1 ? n + ' préstamos' : 'préstamos';
}

async function confirmar_baja() {
  const libro = estado.libro_a_borrar;
  const boton = $('dlg-confirmar');
  poner_aviso('dlg-error', 'dlg-error-texto', '');
  ocupado(boton, true);
  try {
    const resultado = await pedir_con_token('/libros/' + libro.id, { method: 'DELETE' });
    if (resultado === null) return;

    if (resultado.estado === 204) {
      $('dlg').close();
      if (estado.libro_editando === libro.id) formulario_nuevo();
      avisar('Se dio de baja «' + libro.nombre + '».');
      await cargar_panel();
    } else if (resultado.estado === 409) {
      const detalle = texto_de_error(resultado);
      $('dlg-prestamos').textContent = cantidad_de_prestamos(detalle);
      $('dlg-409-detalle').textContent = detalle;
      mostrar('dlg-pregunta', false);
      mostrar('dlg-409', true);
    } else if (resultado.estado === 404) {
      $('dlg-404-detalle').textContent = texto_de_error(resultado);
      mostrar('dlg-pregunta', false);
      mostrar('dlg-404', true);
    } else {
      poner_aviso('dlg-error', 'dlg-error-texto', texto_de_error(resultado));
    }
  } catch (error) {
    poner_aviso('dlg-error', 'dlg-error-texto', mensaje_de_excepcion(error));
  } finally {
    ocupado(boton, false);
  }
}

function al_cerrar_dialogo() {
  // Tras un 404 el libro ya no existe: recargar la lista lo quita.
  if (!$('dlg-404').hidden) {
    if (estado.libro_editando === (estado.libro_a_borrar && estado.libro_a_borrar.id)) formulario_nuevo();
    cargar_panel();
  }
  estado.libro_a_borrar = null;
}

// ---------------------------------------------------------------- Arranque

function iniciar() {
  window.addEventListener('hashchange', mostrar_ruta);

  $('f-autor').addEventListener('change', (e) => {
    estado.autor_filtro = e.target.value;
    estado.pagina_catalogo = 1;
    cargar_catalogo();
  });
  $('quitar-filtro').addEventListener('click', () => {
    estado.autor_filtro = '';
    $('f-autor').value = '';
    cambiar_pagina_catalogo(1);
  });
  $('c-anterior').addEventListener('click', () => cambiar_pagina_catalogo(estado.pagina_catalogo - 1));
  $('c-siguiente').addEventListener('click', () => cambiar_pagina_catalogo(estado.pagina_catalogo + 1));
  $('c-volver').addEventListener('click', () => cambiar_pagina_catalogo(estado.pagina_catalogo - 1));

  $('d-editar').addEventListener('click', () => {
    const libro = libro_detalle;
    ir('#/panel');
    if (libro) editar_libro(libro);
  });

  $('form-login').addEventListener('submit', entrar);
  $('cerrar-sesion').addEventListener('click', cerrar_sesion);

  $('p-nuevo').addEventListener('click', () => { formulario_nuevo(); avisar(''); $('b-nombre').focus(); });
  $('b-cancelar').addEventListener('click', formulario_nuevo);
  $('b-nombre').addEventListener('input', pintar_contador);
  $('form-libro').addEventListener('submit', guardar_libro);
  $('p-anterior').addEventListener('click', () => { estado.pagina_panel -= 1; cargar_panel(); });
  $('p-siguiente').addEventListener('click', () => { estado.pagina_panel += 1; cargar_panel(); });

  $('dlg-confirmar').addEventListener('click', confirmar_baja);
  document.querySelectorAll('[data-cerrar]').forEach((b) => b.addEventListener('click', () => $('dlg').close()));
  $('dlg').addEventListener('close', al_cerrar_dialogo);

  mostrar_ruta();
}

iniciar();
