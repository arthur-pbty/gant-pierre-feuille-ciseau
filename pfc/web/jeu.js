// Page du jeu : scene 3D (three.js), panneau, animation rock et son. L'etat arrive du serveur par /flux (SSE).
(function () {
  "use strict";
  const M = window.GLOVE_MODEL;
  const $ = (id) => document.getElementById(id);
  const DOIGTS = ["index", "middle", "ring", "little"], NOMS_DOIGTS = ["index", "majeur", "annulaire", "auriculaire"];
  const NOMS = { PIERRE: "Pierre", FEUILLE: "Feuille", CISEAU: "Ciseau" };
  const POSES = { PIERRE: [1, 1, 1, 1], FEUILLE: [0, 0, 0, 0], CISEAU: [0, 0, 1, 1] };
  const ANGLE = 80, ECART = 160;           // degres d'un doigt plie ; distance des mains au centre, en mm
  const calme = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------- scene : memes lumieres, fond et grille que le moniteur
  const renderer = new THREE.WebGLRenderer({ canvas: $("view"), antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xe9edee);
  const camera = new THREE.PerspectiveCamera(35, 1, 2, 10000);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xb7c0c4, 0.8));
  const soleil = new THREE.DirectionalLight(0xffffff, 0.5);
  soleil.position.set(400, 900, 500);
  scene.add(soleil);
  const grille = new THREE.GridHelper(1200, 24, 0xc2cbcf, 0xd3dadd);
  grille.position.y = -130;
  scene.add(grille);

  // ---------- une main 3D : celle du depot, avec le gant (toi) ou sans (ordinateur, en miroir)
  function creerMain(gant) {
    const matieres = [], place = new THREE.Group(), monde = new THREE.Group(), noeuds = {}, articulations = [];
    place.position.x = gant ? -ECART : ECART;
    place.rotation.y = gant ? -Math.PI / 2 : Math.PI / 2;        // les deux mains se font face
    monde.rotation.x = -Math.PI / 2;
    if (!gant) place.scale.x = -1;
    place.add(monde); scene.add(place);
    for (const n of M.nodes) {
      const g = new THREE.Group();
      g.position.fromArray(n.o);
      (n.parent ? noeuds[n.parent] : monde).add(g);
      noeuds[n.name] = g;
      if (n.joint) articulations.push({ g, doigt: n.joint, k: n.k, axe: new THREE.Vector3().fromArray(n.axis) });
    }
    for (const p of M.parts) {
      if (!gant && p.mat !== "skin") continue;
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(Float32Array.from(p.v, (v) => v / 20), 3));
      geo.setIndex(p.i);
      geo.computeVertexNormals();
      const couleur = gant ? parseInt((M.materials[p.mat] || "#9aa1a7").slice(1), 16) : 0x7f9aa3;
      const piece = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: couleur, roughness: 0.7, side: THREE.DoubleSide,
        polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 }));
      piece.material.userData.origine = piece.material.color.clone();
      matieres.push(piece.material);
      if (p.mat !== "skin") piece.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo, 28),
        new THREE.LineBasicMaterial({ color: 0x3a454b, transparent: true, opacity: 0.5 })));
      noeuds[p.node].add(piece);
    }
    const flexion = [0, 0, 0, 0];
    return { place, matieres, base: noeuds.base, plier(cible, vitesse) {
      cible.forEach((c, i) => { flexion[i] += (c - flexion[i]) * vitesse; });
      const pouce = 0.55 * Math.min(flexion[2], flexion[3]);      // pas de capteur : il suit l'annulaire et l'auriculaire
      for (const a of articulations) {
        const f = a.doigt === "thumb" ? pouce : flexion[DOIGTS.indexOf(a.doigt)];
        a.g.quaternion.setFromAxisAngle(a.axe, f * ANGLE * a.k * Math.PI / 180);
      }
    } };
  }
  const toi = creerMain(true), ordi = creerMain(false);

  // ---------- animation rock : outils
  const objet = (geo, matiere, parent) => { const x = new THREE.Mesh(geo, matiere); (parent || scene).add(x); return x; };
  const cran = (x) => Math.min(1, Math.max(0, x));
  const ressort = (x) => x <= 0 ? 0 : x >= 1 ? 1 : 1 + 2.7 * Math.pow(x - 1, 3) + 1.7 * Math.pow(x - 1, 2);
  function ranger() {                                                  // tout remettre en place apres une animation
    for (const [m, cote] of [[toi, -1], [ordi, 1]]) {
      m.place.position.set(cote * ECART, 0, 0); m.place.rotation.set(0, cote * Math.PI / 2, 0); m.place.scale.set(-cote, 1, 1);
    }
    $("cri").replaceChildren(); concert.visible = false; eclairer(0);
  }
  function ecrire(mot, bord) {
    $("cri").style.setProperty("--bord", bord);
    $("cri").replaceChildren(...[...mot].map((c, i) => { const s = document.createElement("span"); s.textContent = c; s.style.animationDelay = `${i * -0.07}s, ${0.04 + i * 0.04}s`; return s; }));
  }

  const bois = new THREE.MeshStandardMaterial({ color: 0x8a4b22, roughness: 0.8 });

  // concert de rock : nuit, flammes, projecteurs et guitares
  const concert = new THREE.Group(); scene.add(concert); concert.visible = false;
  const JOUR = new THREE.Color(0xe9edee), NUIT = new THREE.Color(0x140d18);
  function eclairer(k) {
    scene.background.copy(JOUR).lerp(NUIT, k);
    grille.material.opacity = 1 - 0.75 * k; grille.material.transparent = true;
    document.body.classList.toggle("nuit", k > 0.5);
  }
  const lueur = (c, o) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
  const FEUX = [];                                                      // foyers : [x, z, largeur, hauteur]
  for (let x = -520; x <= 520; x += 80) FEUX.push([x, -230, 60, 250]);
  for (let x = -330; x <= 330; x += 82) FEUX.push([x, 215, 46, 105]);
  for (const x of [-440, 440]) FEUX.push([x, -40, 70, 210]);
  const halo = document.createElement("canvas"); halo.width = halo.height = 64;
  const pinceau = halo.getContext("2d"), degrade = pinceau.createRadialGradient(32, 32, 1, 32, 32, 32);
  degrade.addColorStop(0, "rgba(255,255,255,1)"); degrade.addColorStop(0.35, "rgba(255,255,255,.55)"); degrade.addColorStop(1, "rgba(255,255,255,0)");
  pinceau.fillStyle = degrade; pinceau.fillRect(0, 0, 64, 64);
  const grain = new THREE.CanvasTexture(halo), flammeches = [];
  FEUX.forEach(([x, z, l, haut]) => { for (let i = 0; i < 16; i++) {
    const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: grain, transparent: true, opacity: 0.62, blending: THREE.AdditiveBlending, depthWrite: false })); concert.add(m);
    m.userData = { x, z, l, haut, phase: Math.random(), vite: 1.1 + Math.random() * 0.9, dx: Math.random() - 0.5, r: 15 + Math.random() * 13 }; flammeches.push(m);
  } });
  const CHAUD = new THREE.Color(0xffc24a), BRULANT = new THREE.Color(0xff5a12), BRAISE = new THREE.Color(0x8a1020);
  const faisceaux = [[-300, 0xc2185b], [-100, 0x18a0ac], [100, 0xffb300], [300, 0x7c4dff]].map(([x, c]) => {
    const g = new THREE.Group(); g.position.set(x, 520, -260); concert.add(g);
    objet(new THREE.ConeGeometry(105, 760, 28, 1, true), lueur(c, 0.17), g).position.y = -380; return g;
  });
  function guitare(couleur, fleche) {                                    // deux modeles inventes : ronde ou en V
    const g = new THREE.Group(), c = new THREE.Shape();
    if (fleche) { c.moveTo(-14, 34); c.lineTo(14, 34); c.lineTo(62, -78); c.lineTo(34, -82); c.lineTo(0, -22); c.lineTo(-34, -82); c.lineTo(-62, -78); c.closePath(); }
    else { c.moveTo(-12, 22); c.bezierCurveTo(-20, 48, -46, 46, -42, 20); c.bezierCurveTo(-40, 2, -30, -6, -38, -22); c.bezierCurveTo(-62, -66, -26, -88, 0, -84); c.bezierCurveTo(28, -88, 62, -64, 38, -22); c.bezierCurveTo(28, -6, 38, 2, 42, 16); c.bezierCurveTo(46, 38, 22, 44, 12, 22); c.closePath(); }
    const peint = new THREE.MeshStandardMaterial({ color: couleur, roughness: 0.3 }), noir = new THREE.MeshStandardMaterial({ color: 0x1a1a1e, roughness: 0.5 }), clair = new THREE.MeshStandardMaterial({ color: 0xf4efe2, roughness: 0.6 }), chrome = new THREE.MeshStandardMaterial({ color: 0xd5dadd, roughness: 0.3 });
    objet(new THREE.ExtrudeGeometry(c, { depth: 12, bevelEnabled: true, bevelThickness: 3, bevelSize: 3, bevelSegments: 3, curveSegments: 14 }), peint, g).position.z = -6;
    const boite = (l, ht, p, m, x, y, z) => objet(new THREE.BoxGeometry(l, ht, p), m, g).position.set(x, y, z);
    boite(13, 150, 7, bois, 0, 92, 10); boite(13.4, 150, 1.5, noir, 0, 92, 14.2);
    for (let i = 0; i < 9; i++) boite(13.6, 1.4, 1, chrome, 0, 155 - i * (15 - i * 0.5), 15.2);
    boite(34, 9, 4, noir, 0, 6, 11); boite(34, 9, 4, noir, 0, -18, 11); boite(30, 6, 6, chrome, 0, -42, 12);
    boite(22, 36, 8, peint, 4, 184, 9); for (let i = 0; i < 3; i++) { boite(8, 5, 5, clair, 19, 174 + i * 11, 9); boite(8, 5, 5, clair, -11, 174 + i * 11, 9); }
    for (let i = 0; i < 6; i++) boite(0.7, 222, 0.7, clair, -4.5 + i * 1.8, 68, 16.6);
    concert.add(g); return g;
  }
  const guitares = [guitare(0xd81b3c, false), guitare(0xffb300, true)];
  const pluie = Array.from({ length: 8 }, (_, i) => { const g = guitares[i % 2].clone(); concert.add(g); g.userData = { x: -420 + i * 120, z: -150 + (i * 67) % 130, d: (i * 0.37) % 1, v: 0.24 + (i % 3) * 0.05, s: i % 2 ? 2.4 : -2 }; return g; });
  const CORNES = [0, 1, 1, 0];                                          // le signe rock
  const effets = {};
  effets.rock = {
    debut() { ecrire("ROCK'N'ROLL !", "#c62828"); concert.visible = true; },
    // s : secondes depuis le debut ; fin : de 0 a 1 pendant la sortie, une fois le signe lache
    image(s, fin) {
      const k = cran(s / 0.35) * (1 - fin), temps = s * Math.PI * 2 * 2.5 / 2;       // 150 battements par minute
      eclairer(k);
      const tete = calme ? 0 : Math.abs(Math.sin(temps)) * k;                             // les deux mains secouent la tete
      toi.plier(CORNES, 0.5); ordi.plier(CORNES, 0.5);
      for (const [m, cote] of [[toi, -1], [ordi, 1]]) {
        m.place.position.set(cote * (ECART + 5), 12 + 34 * tete, 30);
        m.place.rotation.set(0, cote * Math.PI / 2, cote * -0.3 * tete);
      }
      for (const f of flammeches) {
        const u = f.userData, a = (u.phase + s * u.vite) % 1;
        f.position.set(u.x + u.dx * u.l * (1 - a * 0.7) + 9 * Math.sin(s * 6 + u.phase * 20) * a, -130 + u.haut * k * a, u.z + u.dx * 16);
        const t = u.r * (0.6 + 1.3 * a) * (1 - a * a) * 4.6 * k; f.scale.set(Math.max(0.01, t), Math.max(0.01, t * 1.75), Math.max(0.01, t));
        f.material.color.copy(a < 0.4 ? CHAUD : BRULANT).lerp(a < 0.4 ? BRULANT : BRAISE, a < 0.4 ? a / 0.4 : (a - 0.4) / 0.6);
      }
      faisceaux.forEach((g, i) => { g.rotation.set(0.35, 0, calme ? (i - 1.5) * -0.15 : 0.5 * Math.sin(s * 1.5 + i * 1.6)); g.children[0].material.opacity = 0.17 * k; });
      // deux grandes guitares arrivent en tournoyant, puis jouent en rythme
      guitares.forEach((g, i) => {
        const cote = i ? 1 : -1, entree = ressort((s - 0.25 - i * 0.2) / 0.7), sortie = fin;
        g.visible = s > 0.25 + i * 0.2;
        g.position.set(cote * (105 + 520 * (1 - entree)), 62 + 14 * tete + 620 * sortie * sortie, -150);
        g.rotation.set(-0.6, 0, cote * -0.5 + (1 - entree) * cote * 7 + (calme ? 0 : cote * 0.16 * Math.sin(temps)));
        g.scale.setScalar(1.05);
      });
      for (const g of pluie) {                                                             // et des petites tombent du ciel
        const u = g.userData, a = s * u.v + u.d, chute = a % 1; g.visible = s > 1.2 && !calme && a >= 1;
        g.position.set(u.x, 420 - 760 * chute, u.z); g.rotation.set(s * u.s, s * u.s * 0.6, s * u.s * 0.8); g.scale.setScalar(0.42 * k + 0.001);
      }
      return calme ? 0 : 5 * tete;
    },
  };
  const SORTIE = 0.45;                                                 // secondes de fondu quand le signe est lache
  let effet = null, effetDebut = 0, effetFin = null, effetNumero = 0;

  // ---------- son : fabrique ici, sans fichier (un riff de guitare, une batterie et une foule qui crie)
  let audio = null, sonActif = false;
  function crier(ctx, sortie, quand) {
    const t0 = quand, sol = ctx.createGain(); sol.gain.value = 1.3; sol.connect(sortie);
    const voyelles = [[0, 760, 1250, 2550], [0.34, 720, 1150, 2500], [0.46, 330, 720, 2300], [0.62, 420, 2050, 2700], [3, 400, 2150, 2800]];
    const formants = [0, 1, 2].map((k) => {
      const f = ctx.createBiquadFilter(), v = ctx.createGain();
      f.type = "bandpass"; f.Q.value = [5, 9, 10][k]; v.gain.value = [1, 0.8, 0.45][k];
      f.frequency.setValueAtTime(voyelles[0][k + 1], t0);
      for (const x of voyelles) f.frequency.linearRampToValueAtTime(x[k + 1], t0 + x[0] + 0.001);
      f.connect(v); v.connect(sol); return f;
    });
    for (let i = 0; i < 9; i++) {
      const o = ctx.createOscillator(), v = ctx.createGain(), vib = ctx.createOscillator(), prof = ctx.createGain();
      const h = [118, 131, 147, 156, 175, 196, 220, 247, 294][i] * (0.97 + Math.random() * 0.06), d = t0 + Math.random() * 0.07;
      o.type = "sawtooth";
      o.frequency.setValueAtTime(h * 0.9, d); o.frequency.linearRampToValueAtTime(h, d + 0.3);
      o.frequency.linearRampToValueAtTime(h * 1.45, d + 0.95); o.frequency.linearRampToValueAtTime(h * 1.35, d + 2.1); o.frequency.linearRampToValueAtTime(h * 0.8, d + 3);
      vib.frequency.value = 5 + Math.random() * 2; prof.gain.value = h * 0.025; vib.connect(prof); prof.connect(o.frequency);
      v.gain.setValueAtTime(0, d); v.gain.linearRampToValueAtTime(0.3, d + 0.05); v.gain.setValueAtTime(0.3, d + 2.2); v.gain.linearRampToValueAtTime(0, d + 3);
      o.connect(v); for (const f of formants) v.connect(f);
      o.start(d); vib.start(d); o.stop(d + 3.05); vib.stop(d + 3.05);
    }
  }
  // le riff (6,4 s) est rejoue tant que le signe est tenu, puis coupe en fondu
  const RIFF_DUREE = 32 * 0.2;
  let son = null;
  function demarrerSon(nom) {
    if (!sonActif || nom !== "rock") return;
    const limite = audio.createDynamicsCompressor(), volume = audio.createGain();
    limite.threshold.value = -12; limite.ratio.value = 12; volume.gain.value = 0.62;
    limite.connect(volume); volume.connect(audio.destination);
    const debut = audio.currentTime + 0.02;
    son = { limite, volume, debut, prochain: debut };
    entretenirSon();
  }
  function entretenirSon() {                                           // programme le tour suivant un peu a l'avance
    if (!son) return;
    while (son.prochain < audio.currentTime + 1) {
      concerter(audio, son.limite, son.prochain, son.prochain === son.debut);
      son.prochain += RIFF_DUREE;
    }
  }
  function couperSon() {
    if (!son) return;
    const volume = son.volume;
    volume.gain.setTargetAtTime(0, audio.currentTime, SORTIE / 4);
    setTimeout(() => volume.disconnect(), 2000);
    son = null;
  }
  function concerter(ctx, sortie, t0, premier) {                                       // riff original, batterie ; la foule au premier tour
    const C = 0.2, courbe = new Float32Array(1024); for (let i = 0; i < 1024; i++) courbe[i] = Math.tanh((i / 512 - 1) * 9);
    const entree = ctx.createGain(), sature = ctx.createWaveShaper(), ampli = ctx.createBiquadFilter(), coupe = ctx.createBiquadFilter(), v = ctx.createGain();
    entree.gain.value = 0.5; sature.curve = courbe; sature.oversample = "2x"; ampli.type = "lowpass"; ampli.frequency.value = 3400; coupe.type = "highpass"; coupe.frequency.value = 90; v.gain.value = 0.3;
    entree.connect(sature); sature.connect(ampli); ampli.connect(coupe); coupe.connect(v); v.connect(sortie);
    const accord = (t, demi, duree) => { for (const [x, g] of [[0, 1], [7, 0.8], [12, 0.6]]) for (const faux of [-5, 5]) {
      const o = ctx.createOscillator(), a = ctx.createGain(); o.type = "sawtooth"; o.frequency.value = 82.41 * Math.pow(2, (demi + x) / 12); o.detune.value = faux;
      a.gain.setValueAtTime(0, t); a.gain.linearRampToValueAtTime(0.4 * g, t + 0.008); a.gain.setValueAtTime(0.4 * g, t + duree * 0.8); a.gain.linearRampToValueAtTime(0, t + duree);
      o.connect(a); a.connect(entree); o.start(t); o.stop(t + duree + 0.02);
    } };
    const bruit = (t, duree, force, bas) => {
      const n = Math.round(ctx.sampleRate * duree), b = ctx.createBuffer(1, n, ctx.sampleRate), x = b.getChannelData(0);
      for (let i = 0; i < n; i++) x[i] = (Math.random() * 2 - 1) * Math.exp(-5 * i / n);
      const q = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); q.buffer = b; f.type = "highpass"; f.frequency.value = bas; g.gain.value = force; q.connect(f); f.connect(g); g.connect(sortie); q.start(t);
    };
    // demi-tons au-dessus du mi grave, et duree en croches
    const RIFF = [[0, 1], [0, 1], [5, 1], [0, 1], [3, 2], [0, 1], [6, 1], [5, 2], [0, 1], [3, 1], [0, 1], [-2, 1], [0, 2]];
    for (let tour = 0; tour < 2; tour++) { let p = tour * 16; for (const [d, l] of RIFF) { accord(t0 + p * C, d, l * C * 0.95); p += l; } }
    for (let i = 0; i < 32; i++) {
      bruit(t0 + i * C, 0.06, 0.16, 7000);
      if (i % 8 === 0 || i % 8 === 3 || i % 8 === 6) note(ctx, sortie, t0 + i * C, "sine", 150, 42, 0.2, 0.75);
      if (i % 4 === 2) bruit(t0 + i * C, 0.2, 0.4, 1200);
    }
    if (premier) { bruit(t0, 1.2, 0.3, 4500); crier(ctx, sortie, t0 + 4.6); }    // coup de cymbale, puis la foule
  }
  function note(ctx, sortie, t, forme, de, a, duree, force) {
    const o = ctx.createOscillator(), v = ctx.createGain(); o.type = forme;
    o.frequency.setValueAtTime(de, t); o.frequency.exponentialRampToValueAtTime(a, t + duree);
    v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(force, t + 0.01); v.gain.exponentialRampToValueAtTime(0.001, t + duree);
    o.connect(v); v.connect(sortie); o.start(t); o.stop(t + duree + 0.02);
  }

  camera.position.set(0, 560, 640);
  const controls = new THREE.OrbitControls(camera, renderer.domElement);
  controls.target.set(0, -10, 0);
  controls.enableDamping = true;

  function cadrer() {
    const w = innerWidth, h = innerHeight, etroit = w <= 820;
    const pw = etroit ? 0 : 364, ph = etroit ? h * 0.46 : 0;      // place prise par le panneau
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    const libre = (w - pw) / (h - ph);                            // recule si la zone libre est etroite
    const angle = 2 * Math.atan(Math.tan(17.5 * Math.PI / 180) * Math.max(1, 1.25 / libre) * h / (h - ph));
    camera.fov = angle * 180 / Math.PI;
    camera.setViewOffset(w, h, pw / 2, ph / 2, w, h);
    camera.updateProjectionMatrix();
  }
  addEventListener("resize", cadrer);
  cadrer();

  // ---------- orientation de ta main ; la direction « avant » est reprise a chaque manche
  const q = new THREE.Quaternion(), cap = new THREE.Quaternion(), neutre = new THREE.Quaternion(), HAUT = new THREE.Vector3(0, 0, 1);
  let capPris = false;
  function reprendreCap() {
    const d = new THREE.Vector3(0, 1, 0).applyQuaternion(q);
    if (Math.hypot(d.x, d.y) > 0.3) { cap.setFromAxisAngle(HAUT, Math.atan2(d.x, d.y)); capPris = true; }
  }

  // ---------- panneau
  const lignes = DOIGTS.map((_, i) => {
    const nom = document.createElement("b"), barre = document.createElement("div"), plein = document.createElement("i"), valeur = document.createElement("span");
    nom.textContent = NOMS_DOIGTS[i]; barre.className = "bar"; barre.appendChild(plein);
    for (const x of [nom, barre, valeur]) $("fingers").appendChild(x);
    return { plein, valeur };
  });
  const texte = (id, t) => { if ($(id).textContent !== String(t)) $(id).textContent = t; };

  let e = null, phase = "";
  function afficher() {
    if (e.gant && e.gant.quaternion) {
      const g = e.gant.quaternion;
      q.set(g[1], g[2], g[3], g[0]).normalize();
      if (!capPris || (e.phase === "compte" && phase !== "compte")) reprendreCap();
    }
    if (e.phase === "effet" && e.numero !== effetNumero) {
      couperSon(); ranger();
      effetNumero = e.numero; effet = effets[e.effet]; effetDebut = performance.now(); effetFin = null; $("cri").style.visibility = "visible";
      effet.debut(effetDebut);
      demarrerSon(e.effet);
    } else if (e.phase !== "effet" && effet && effetFin === null) { effetFin = performance.now(); couperSon(); }   // signe lache : fondu
    phase = e.phase;
    const fini = e.phase === "resultat", compte = e.phase === "compte" || e.phase === "prevu";
    texte("pts-toi", e.score.toi); texte("pts-ordi", e.score.ordi);
    texte("geste-toi", fini && e.vrai ? NOMS[e.vrai] : "");
    texte("geste-ordi", fini && e.ordi ? NOMS[e.ordi] : "");
    for (const [id, moi, autre] of [["geste-toi", "toi", "ordi"], ["geste-ordi", "ordi", "toi"]])
      $(id).className = "geste" + (fini && e.gagnant === moi ? " gagne" : fini && e.gagnant === autre ? " perdu" : "");
    texte("compte", compte ? (e.temps === 4 ? "JOUE !" : e.temps) : "");
    $("compte").className = compte && e.temps === 4 ? "joue" : "";

    let annonce = "", detail = "";
    if (!e.connecte) { annonce = "Pas de données du gant"; detail = "Lance python monitor.py dans un autre terminal et vérifie que le gant est branché."; }
    else if (e.phase === "attente") { annonce = "Ferme le poing pour lancer la manche."; detail = "Fais ton geste sur « JOUE » et garde-le un instant."; }
    else if (e.phase === "effet") {
      annonce = { rock: "Concert surprise !" }[e.effet];
      detail = "Il dure tant que tu gardes le signe. Le score ne bouge pas.";
    }
    else if (compte) annonce = e.temps === 4 ? "Fais ton geste !" : "Garde le poing fermé…";
    else if (e.message) annonce = e.message;
    else {
      annonce = { toi: "Tu gagnes la manche !", ordi: "L'ordinateur gagne la manche.", egalite: "Égalité." }[e.gagnant];
      if (e.note) detail = e.note;
      else if (e.mode === "triche" && e.avance > 0) detail = `J'avais deviné ${NOMS[e.vrai].toLowerCase()} ${e.avance.toFixed(2).replace(".", ",")} s avant la fin de ton geste.`;
    }
    texte("annonce", annonce); texte("detail", detail);
    $("dot").className = "dot" + (e.connecte ? " live" : "");
    texte("rate", e.connecte && e.gant && e.gant.rate ? e.gant.rate + " Hz" : "");
    const calibre = e.connecte && e.gant ? e.gant.calibrated : null;
    texte("etat-calibrage", calibre === true ? "fait" : calibre === false ? "à faire" : "");
    $("etat-calibrage").className = calibre === false ? "a-faire" : "";
    e.main.forEach((v, i) => { lignes[i].plein.style.width = v * 100 + "%"; lignes[i].valeur.textContent = v.toFixed(2); });
    texte("manches", e.manches); texte("egalites", e.score.egalite); texte("rocks", e.rocks); texte("devines", `${e.devines} sur ${e.manches}`);
    for (const m of ["triche", "honnete"]) $(m).setAttribute("aria-pressed", e.mode === m);
  }

  (function image(t) {
    if (e) {
      if (!effet) toi.plier(e.main, 0.6);
      toi.base.quaternion.slerp($("suivre").checked && e.connecte ? cap.clone().multiply(q) : neutre, 0.6);
    }
    let secousse = 0;
    if (effet) {
      const t = performance.now(), fin = effetFin === null ? 0 : cran((t - effetFin) / 1000 / SORTIE);
      secousse = effet.image((t - effetDebut) / 1000, fin);
      if (effetFin === null) entretenirSon();
      if (fin >= 1) { effet = null; effetFin = null; ranger(); }
    }
    else if (e) {
      ordi.plier(e.phase === "resultat" && e.ordi ? POSES[e.ordi] : POSES.PIERRE, 0.5);
      const saut = e.phase === "compte" && e.temps < 4 && !calme ? 55 * Math.abs(Math.sin(t / 600 * Math.PI)) : 0;
      ordi.place.position.y += (saut - ordi.place.position.y) * 0.5;
    }
    controls.update();
    const dx = secousse * (Math.random() - 0.5), dy = secousse * (Math.random() - 0.5);
    camera.position.x += dx; camera.position.y += dy;
    renderer.render(scene, camera);
    camera.position.x -= dx; camera.position.y -= dy;
    requestAnimationFrame(image);
  })(0);

  const flux = new EventSource("/flux");
  flux.onmessage = (m) => { e = JSON.parse(m.data); afficher(); };
  flux.onerror = () => { $("dot").className = "dot"; texte("annonce", "Le jeu est arrêté."); texte("detail", "Relance python -m pfc : la page se reconnectera toute seule."); };
  for (const m of ["triche", "honnete"]) $(m).addEventListener("click", () => fetch("/mode/" + m, { method: "POST" }));
  $("zero").addEventListener("click", () => fetch("/zero", { method: "POST" }));
  for (const nom of ["flat", "fist"]) $("calibrer-" + nom).addEventListener("click", async () => {
    let message;
    try { message = (await (await fetch("/calibrer/" + nom, { method: "POST" })).json()).message; }
    catch { message = "Le jeu ne répond pas."; }
    texte("msg-calibrage", message);
  });
  $("son").addEventListener("click", () => {                    // un navigateur n'autorise le son qu'apres un clic
    audio = audio || new (window.AudioContext || window.webkitAudioContext)();
    audio.resume();
    sonActif = !sonActif;
    if (!sonActif) couperSon();
    $("son").textContent = sonActif ? "Son activé" : "Activer le son"; $("son").setAttribute("aria-pressed", sonActif);
  });
})();
