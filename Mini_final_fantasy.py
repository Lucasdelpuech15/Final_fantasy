# -*- coding: utf-8 -*-
import os
import pygame
from random import *

# =====================================================================
#  RÉGLAGES (tu peux tout modifier ici)
# =====================================================================
DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

LARGEUR, HAUTEUR = 640, 480     # zone de jeu (en pixels)
HAUTEUR_PANNEAU = 110           # bandeau d'infos sous la zone de jeu
FPS = 60                        # images par seconde
VITESSE = 100                   # vitesse du héros (pixels par seconde)
TAILLE_PAS = 16                 # tous les 16 pixels parcourus = 1 pas
PAS_SANS_COMBAT = 12            # nombre de pas "tranquilles" après un combat
PROBA_COMBAT = 0.04             # chance (4 %) de rencontrer un monstre à chaque pas ensuite
RAYON_DECLENCHEMENT = 28        # distance (pixels) pour activer l'escalier / le boss
RAYON_COFFRE = 22               # distance (pixels) à laquelle un coffre s'ouvre tout seul
ECHELLE_COFFRE = 2              # taille des coffres à l'écran (2 = deux fois l'image d'origine)
MONTRER_ESCALIER = True         # False : jamais de cercle bleu (interrupteur général)
RAYON_INDICE = 110              # cartes en mode "proche" : le cercle bleu apparaît à cette distance (pixels)

# --- le héros au départ ---
HEROS_PV = 150
HEROS_ATTAQUE = 10
HEROS_POTIONS = 3
SOIN_POTION = 20                # PV rendus par une potion (améliorable avec une "super potion")
PROBA_POTION = 0.10             # chance qu'un monstre vaincu laisse tomber une potion

# --- XP et niveaux ---
XP_BASE = 12                    # XP pour passer du niveau N au niveau N+1 :
XP_PAR_NIVEAU = 15              #   XP_BASE + XP_PAR_NIVEAU x N   (niveau 1 -> 2 : 27 XP, puis 42, 57...)
PV_PAR_NIVEAU = 10              # gain de PV max à chaque niveau
ATTAQUE_PAR_NIVEAU = 2          # gain d'attaque à chaque niveau
SOIN_PAR_NIVEAU = 20           # PV rendus à chaque niveau gagné

# --- monstres et boss ---
BONUS_PV_ETAGE = 0.50           # chaque carte plus profonde : +50 % de PV pour les monstres
BONUS_ATTAQUE_ETAGE = 0.35      #   +35 % d'attaque
BONUS_XP_ETAGE = 0.65           #   +65 % d'XP gagnée
IFRIT_PV = 150
IFRIT_ATTAQUE = 22

# --- changement de carte ---
SOIN_ETAGE = 30                 # PV rendus en arrivant sur une nouvelle carte
POTIONS_ETAGE = 2               # potions offertes en arrivant sur une nouvelle carte


# ----- objets que l'on peut trouver dans les coffres -----
def arme(nom, bonus):
    """Une arme : ajoute `bonus` à l'attaque (on garde toujours la meilleure)."""
    return dict(type="arme", nom=nom, bonus=bonus)

def potions(nombre):
    """Des potions de soin."""
    return dict(type="potions", nombre=nombre)

def super_potion(nom, plus):
    """Améliore pour toujours toutes les potions : elles soignent `plus` PV de plus."""
    return dict(type="soin", nom=nom, plus=plus)


# Les cartes, dans l'ordre. Les coordonnées (depart, sortie, boss, coffres) sont en
# pixels de l'IMAGE D'ORIGINE (avant zoom). Une carte n'est chargée en mémoire
# que lorsque le héros arrive dessus.
#   indice : "toujours" = cercle bleu toujours visible sur l'escalier
#            "proche"   = le cercle n'apparaît que quand on s'approche (escalier plus caché)
#            "jamais"   = aucun cercle
#   coffres : liste de (position, objet)
CARTES = [
    dict(nom="Earth Cave L1", fichier="Cave_L1.png", masque="masque_L1.txt", zoom=3,
         depart=(100, 66), sortie=(203, 121), indice="proche", monstres=["orc", "flamme"],
         coffres=[((145, 31), potions(2)),
                  ((170, 165), arme("Épée de bronze", 3)),
                  ((124, 197), potions(1))],
         intro="Cette grotte cache un passage vers les profondeurs... Explore-la, et ouvre les coffres !"),
    dict(nom="Earth Cave L3", fichier="Cave_L3.png", masque="masque_L3.txt", zoom=2,
         depart=(252, 487), sortie=(52, 95), indice="toujours", monstres=["orc", "flamme", "mage"],
         coffres=[((294, 80), arme("Épée d'acier", 6)),
                  ((535, 220), super_potion("Super potion", 15)),
                  ((116, 232), potions(2)),
                  ((535, 385), arme("Lame runique", 10))],
         intro="Des salles aux trésors se cachent ici. L'escalier est tout en haut à gauche, près de la salle aux chauves-souris."),
    dict(nom="Earth Cave L4", fichier="Cave_L4.png", masque="masque_L4.txt", zoom=3,
         depart=(140, 258), boss=(37, 206), indice="toujours", monstres=["flamme", "mage", "orc"],
         coffres=[((88, 14), potions(3)),
                  ((243, 262), arme("Épée de feu", 14))],
         intro="Une présence terrifiante se cache dans la salle aux piliers, à gauche... Prépare-toi avant d'y entrer !"),
]

# nom affiché, PV, attaque, fichier image, XP donnée  (stats de base, sur la première carte)
TYPES_MONSTRES = {
    "orc":    ("Orc",         50, 9,  "orc.png",    12),
    "flamme": ("Flamme",      40, 7,  "flamme.png", 10),
    "mage":   ("Mage sombre", 45, 11, "mage.png",   15),
}


# =====================================================================
#  PERSONNAGES
# =====================================================================
class Heros :
    def __init__(self, nom, hp, attaque, potions):
        self.nom = nom
        self.hp = hp
        self.hp_max = hp
        self.attaque = attaque              # attaque de base (augmente avec les niveaux)
        self.potions = potions
        self.soin = SOIN_POTION             # PV rendus par une potion
        self.niveau = 1
        self.xp = 0
        self.arme = "Couteau rouillé"
        self.bonus_arme = 0

    def est_vivant(self):
        return self.hp > 0

    def attaque_totale(self):
        """Attaque de base + bonus de l'arme équipée."""
        return self.attaque + self.bonus_arme

    def attaquer(self, monstre):
        degats = self.attaque_totale()
        monstre.hp -= degats
        message = f"{self.nom} attaque {monstre.nom} et lui inflige {degats} points de dégâts."
        print(message)
        return message

    def utiliser_potion(self):
        if self.potions > 0:
            soin = self.soin
            self.hp = min(self.hp + soin, self.hp_max)
            self.potions -= 1
            message = f"{self.nom} utilise une potion et récupère {soin} points de vie !"
        else:
            message = f"{self.nom} n'a plus de potions !"
        print(message)
        return message

    def xp_necessaire(self):
        """XP à atteindre pour passer au niveau suivant."""
        return XP_BASE + XP_PAR_NIVEAU * self.niveau

    def gagner_xp(self, quantite):
        """Ajoute de l'XP. Renvoie le nombre de niveaux gagnés (0, 1 ou plus)."""
        self.xp += quantite
        gagnes = 0
        while self.xp >= self.xp_necessaire():
            self.xp -= self.xp_necessaire()
            self.niveau += 1
            self.hp_max += PV_PAR_NIVEAU
            self.attaque += ATTAQUE_PAR_NIVEAU
            self.hp = min(self.hp + SOIN_PAR_NIVEAU, self.hp_max)
            gagnes += 1
        return gagnes

    def equiper(self, nom, bonus):
        """Équipe l'arme si elle est meilleure que l'actuelle. Renvoie True si elle est équipée."""
        if bonus > self.bonus_arme:
            self.arme = nom
            self.bonus_arme = bonus
            return True
        return False


class Monstre:
    def __init__(self, nom, hp, attaque, image=None, xp=0):
        self.nom = nom
        self.hp = hp
        self.hp_max = hp
        self.attaque = attaque
        self.image = image          # nom du fichier image dans le dossier assets
        self.xp = xp                # XP donnée au héros quand on le bat

    def est_vivant(self):
        return self.hp > 0

    def attaquer(self, heros):
        heros.hp -= self.attaque
        message = f"{self.nom} attaque {heros.nom} et lui inflige {self.attaque} points de dégâts."
        print(message)
        return message


def creer_monstre(type_monstre, niveau):
    """Crée un monstre aléatoire. Plus on descend (niveau 0, 1, 2), plus il est fort."""
    nom, hp, attaque, image, xp = TYPES_MONSTRES[type_monstre]
    hp = round(hp * (1 + BONUS_PV_ETAGE * niveau))
    attaque = round(attaque * (1 + BONUS_ATTAQUE_ETAGE * niveau))
    xp = round(xp * (1 + BONUS_XP_ETAGE * niveau))
    return Monstre(nom, hp, attaque, image, xp)


def creer_boss():
    return Monstre("Ifrit", IFRIT_PV, IFRIT_ATTAQUE, "ifrit.png", xp=0)


# =====================================================================
#  CARTE (une image + un masque qui dit où l'on peut marcher + des coffres)
# =====================================================================
class Coffre:
    def __init__(self, pos, objet):
        self.pos = pos              # position (pixels de l'image d'origine)
        self.objet = objet          # ce qu'il contient (voir arme(), potions(), super_potion())
        self.ouvert = False


class Carte:
    def __init__(self, nom, fichier, masque, zoom, depart, sortie=None, boss=None,
                 monstres=(), intro="", coffres=(), indice="toujours"):
        self.nom = nom
        self.fichier = fichier
        self.fichier_masque = masque
        self.zoom = zoom
        self.depart = depart
        self.sortie = sortie
        self.boss = boss
        self.monstres = list(monstres)
        self.intro = intro
        self.indice = indice
        self.coffres = [Coffre(pos, objet) for pos, objet in coffres]
        self.image = None           # pas chargée tant qu'on n'y est pas arrivé
        self.masque = None
        self.sprites_coffre = {}
        self.largeur = 0
        self.hauteur = 0

    def charger(self):
        image = pygame.image.load(os.path.join(DOSSIER, self.fichier)).convert()
        self.image = pygame.transform.scale(
            image, (image.get_width() * self.zoom, image.get_height() * self.zoom))
        self.largeur, self.hauteur = self.image.get_size()
        with open(os.path.join(DOSSIER, self.fichier_masque)) as f:
            self.masque = [ligne.strip() for ligne in f if ligne.strip()]
        for etat in ("ferme", "ouvert"):
            sprite = pygame.image.load(os.path.join(DOSSIER, f"coffre_{etat}.png")).convert_alpha()
            self.sprites_coffre[etat] = pygame.transform.scale(
                sprite, (sprite.get_width() * ECHELLE_COFFRE, sprite.get_height() * ECHELLE_COFFRE))

    def liberer(self):
        self.image = None
        self.masque = None
        self.sprites_coffre = {}

    def en_pixels(self, point):
        """Convertit un point de l'image d'origine en pixels de l'écran (zoom appliqué)."""
        return (point[0] + 0.5) * self.zoom, (point[1] + 0.5) * self.zoom

    def est_marchable(self, x, y):
        mx = int(x // self.zoom)
        my = int(y // self.zoom)
        if my < 0 or my >= len(self.masque) or mx < 0 or mx >= len(self.masque[my]):
            return False
        return self.masque[my][mx] == "1"

    def est_proche(self, point, x, y, rayon=RAYON_DECLENCHEMENT):
        px, py = self.en_pixels(point)
        return (px - x) ** 2 + (py - y) ** 2 <= rayon ** 2


class Deplacement:
    def __init__(self, heros, x, y):
        self.heros = heros
        self.x = x
        self.y = y
        self.regard = "gauche"      # "gauche" ou "droite" (pour choisir le bon sprite)

    def deplacer(self, dx, dy, carte):
        """Déplace le héros de (dx, dy) pixels si le terrain est marchable.
        Renvoie la distance réellement parcourue."""
        ancien_x, ancien_y = self.x, self.y
        # on avance par petites étapes de 2 pixels maximum pour ne jamais traverser un mur
        etapes = int(max(abs(dx), abs(dy)) // 2) + 1
        sx, sy = dx / etapes, dy / etapes
        for _ in range(etapes):
            if sx != 0 and carte.est_marchable(self.x + sx, self.y):
                self.x += sx
            if sy != 0 and carte.est_marchable(self.x, self.y + sy):
                self.y += sy
        if dx < 0:
            self.regard = "gauche"
        elif dx > 0:
            self.regard = "droite"
        return abs(self.x - ancien_x) + abs(self.y - ancien_y)


# =====================================================================
#  BOUTON (pour les combats)
# =====================================================================
class Bouton:
    def __init__(self, texte, x, y, largeur=170, hauteur=38):
        self.texte = texte
        self.rect = pygame.Rect(x, y, largeur, hauteur)

    def dessiner(self, surface, police, actif=True):
        survol = actif and self.rect.collidepoint(pygame.mouse.get_pos())
        if not actif:
            fond, bord, texte = (50, 50, 60), (90, 90, 100), (130, 130, 140)
        elif survol:
            fond, bord, texte = (230, 130, 40), (255, 220, 160), (255, 255, 255)
        else:
            fond, bord, texte = (150, 70, 20), (255, 180, 100), (255, 255, 255)
        pygame.draw.rect(surface, fond, self.rect)
        pygame.draw.rect(surface, bord, self.rect, 2)
        image = police.render(self.texte, True, texte)
        surface.blit(image, (self.rect.centerx - image.get_width() // 2,
                             self.rect.centery - image.get_height() // 2))


# =====================================================================
#  LE JEU (fenêtre, exploration, combats)
# =====================================================================
class Jeu:
    def __init__(self, nom):
        self.nom = nom
        pygame.init()
        pygame.display.set_caption("Cadeau Papa - Earth Cave")
        self.ecran = pygame.display.set_mode((LARGEUR, HAUTEUR + HAUTEUR_PANNEAU))
        self.vue = pygame.Surface((LARGEUR, HAUTEUR))      # la zone de jeu
        self.horloge = pygame.time.Clock()

        self.police = pygame.font.SysFont("arial", 15)
        self.police_gras = pygame.font.SysFont("arial", 16, bold=True)
        self.police_info = pygame.font.SysFont("arial", 14, bold=True)
        self.police_moyenne = pygame.font.SysFont("arial", 22, bold=True)
        self.police_titre = pygame.font.SysFont("arial", 48, bold=True)

        # images des personnages (les cartes, elles, sont chargées plus tard)
        noms = {"gauche": "heros_gauche.png", "droite": "heros_droite.png",
                "heros_combat": "heros_combat.png", "ifrit.png": "ifrit.png"}
        for type_monstre in TYPES_MONSTRES.values():
            fichier = type_monstre[3]
            noms[fichier] = fichier
        self.images = {}
        for cle, fichier in noms.items():
            self.images[cle] = pygame.image.load(os.path.join(DOSSIER, fichier)).convert_alpha()

        # boutons de combat (dessinés sur le sol de la scène)
        y = 428
        self.btn_attaque = Bouton("Attaquer (A)", 40, y)
        self.btn_potion = Bouton("Potion (P)", 235, y)
        self.btn_fuite = Bouton("Fuir (F)", 430, y)
        self.btn_rejouer = Bouton("Rejouer", LARGEUR // 2 - 85, HAUTEUR // 2 + 90)

        self.total_coffres = sum(len(c.get("coffres", ())) for c in CARTES)
        self.temps = 0                  # temps écoulé (en millisecondes)
        self.recommencer()

    # ------------------------------------------------------------------
    #  Démarrage / redémarrage
    # ------------------------------------------------------------------
    def recommencer(self):
        self.heros = Heros(self.nom, HEROS_PV, HEROS_ATTAQUE, HEROS_POTIONS)
        self.numero = 0
        self.carte = None
        self.monstre = None
        self.tour_joueur = False
        self.log = []
        self.evenements = []            # actions programmées : (temps, fonction)
        self.pas_depuis_combat = 0
        self.distance = 0.0
        self.boss_vaincu = False
        self.coffres_ouverts = 0
        self.banniere = None
        self.flash_actif = False
        self.flash_debut = 0
        self.clignote = {"monstre": 0, "heros": 0}
        self.charger_carte(0)
        self.afficher(f"Bienvenue {self.nom} ! Déplace-toi avec les flèches ou ZQSD. "
                      + self.carte.intro)

    def charger_carte(self, numero):
        """Charge la carte `numero` (c'est ici, et seulement ici, que son image apparaît)."""
        self.numero = numero
        self.carte = Carte(**CARTES[numero])
        self.carte.charger()
        x, y = self.carte.en_pixels(self.carte.depart)
        self.dep = Deplacement(self.heros, x, y)
        self.pas_depuis_combat = 0
        self.etat = "explore"

    # ------------------------------------------------------------------
    #  Boucle principale
    # ------------------------------------------------------------------
    def lancer(self):
        en_cours = True
        while en_cours:
            dt = min(self.horloge.tick(FPS), 40)        # millisecondes depuis la dernière image
            for evenement in pygame.event.get():
                if evenement.type == pygame.QUIT:
                    en_cours = False
                elif evenement.type == pygame.KEYDOWN:
                    if evenement.key == pygame.K_ESCAPE:
                        en_cours = False
                    else:
                        self.touche_appuyee(evenement.key)
                elif evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 1:
                    self.clic(evenement.pos)
            self.mettre_a_jour(dt)
            self.dessiner()
            pygame.display.flip()
        pygame.quit()

    def mettre_a_jour(self, dt):
        """Fait avancer le jeu de `dt` millisecondes."""
        self.temps += dt
        prets = [e for e in self.evenements if e[0] <= self.temps]
        self.evenements = [e for e in self.evenements if e[0] > self.temps]
        for _, action in sorted(prets, key=lambda e: e[0]):
            action()
        if self.etat == "explore":
            self.explorer(dt / 1000)

    def planifier(self, delai_ms, action):
        """Exécutera `action` dans `delai_ms` millisecondes."""
        self.evenements.append((self.temps + delai_ms, action))

    # ------------------------------------------------------------------
    #  Commandes
    # ------------------------------------------------------------------
    def touche_appuyee(self, touche):
        if self.etat == "combat":
            if touche in (pygame.K_a, pygame.K_SPACE, pygame.K_RETURN):
                self.action_attaquer()
            elif touche == pygame.K_p:
                self.action_potion()
            elif touche == pygame.K_f:
                self.action_fuir()
        elif self.etat == "fin" and touche in (pygame.K_RETURN, pygame.K_SPACE):
            self.recommencer()

    def clic(self, position):
        if self.etat == "combat":
            if self.btn_attaque.rect.collidepoint(position):
                self.action_attaquer()
            elif self.btn_potion.rect.collidepoint(position):
                self.action_potion()
            elif self.btn_fuite.rect.collidepoint(position):
                self.action_fuir()
        elif self.etat == "fin" and self.btn_rejouer.rect.collidepoint(position):
            self.recommencer()

    def direction(self):
        """Lit le clavier : renvoie (dx, dy) avec des valeurs -1, 0 ou 1."""
        t = pygame.key.get_pressed()
        gauche = t[pygame.K_LEFT] or t[pygame.K_q] or t[pygame.K_a]
        droite = t[pygame.K_RIGHT] or t[pygame.K_d]
        haut = t[pygame.K_UP] or t[pygame.K_z] or t[pygame.K_w]
        bas = t[pygame.K_DOWN] or t[pygame.K_s]
        return int(bool(droite)) - int(bool(gauche)), int(bool(bas)) - int(bool(haut))

    # ------------------------------------------------------------------
    #  Exploration
    # ------------------------------------------------------------------
    def explorer(self, dt):
        dx, dy = self.direction()
        if dx and dy:
            dx *= 0.7071
            dy *= 0.7071

        parcouru = self.dep.deplacer(dx * VITESSE * dt, dy * VITESSE * dt, self.carte)

        if parcouru > 0:
            self.distance += parcouru
            while self.distance >= TAILLE_PAS:
                self.distance -= TAILLE_PAS
                self.pas_depuis_combat += 1
                if self.pas_depuis_combat >= PAS_SANS_COMBAT and random() < PROBA_COMBAT:
                    type_monstre = choice(self.carte.monstres)
                    self.lancer_combat(creer_monstre(type_monstre, self.numero))
                    return

        # --- les coffres : ils s'ouvrent quand on s'en approche ---
        for coffre in self.carte.coffres:
            if not coffre.ouvert and self.carte.est_proche(coffre.pos, self.dep.x, self.dep.y,
                                                           RAYON_COFFRE):
                self.ouvrir_coffre(coffre)

        # --- l'escalier : la carte suivante n'apparaît qu'en arrivant ici ---
        if self.carte.sortie and self.carte.est_proche(self.carte.sortie, self.dep.x, self.dep.y):
            self.descendre()
        # --- le boss ---
        elif self.carte.boss and not self.boss_vaincu \
                and self.carte.est_proche(self.carte.boss, self.dep.x, self.dep.y):
            self.afficher("Un souffle brûlant envahit la salle... Ifrit apparaît !")
            self.lancer_combat(creer_boss())

    def ouvrir_coffre(self, coffre):
        """Ouvre le coffre et applique son contenu au héros."""
        coffre.ouvert = True
        self.coffres_ouverts += 1
        h = self.heros
        objet = coffre.objet
        if objet["type"] == "arme":
            if h.equiper(objet["nom"], objet["bonus"]):
                court = f"{objet['nom']}  (attaque +{objet['bonus']})"
                message = (f"Tu trouves {objet['nom']} (attaque +{objet['bonus']}) ! "
                           f"Ton attaque passe à {h.attaque_totale()}.")
            else:                                   # arme moins bonne que celle qu'on a déjà
                h.potions += 1
                court = f"{objet['nom']}  (moins bon que ton arme : revendu, +1 potion)"
                message = (f"Tu trouves {objet['nom']}, mais ton arme est meilleure. "
                           f"Tu le revends : +1 potion.")
        elif objet["type"] == "potions":
            h.potions += objet["nombre"]
            court = f"{objet['nombre']} potion" + ("s" if objet["nombre"] > 1 else "")
            message = f"Tu trouves {court} ! Tu en as maintenant {h.potions}."
        else:                                       # "soin" : super potion
            h.soin += objet["plus"]
            court = f"{objet['nom']}  (potions : {h.soin} PV)"
            message = f"Tu trouves une {objet['nom']} ! Tes potions soignent maintenant {h.soin} PV."
        self.afficher("Coffre ouvert ! " + message)
        self.afficher_banniere(["Coffre ouvert !", court], 3200)

    def camera(self):
        """Position (en pixels) du coin haut-gauche de ce que l'on voit de la carte."""
        c = self.carte
        cx = self.dep.x - LARGEUR / 2
        cy = self.dep.y - 27 - HAUTEUR / 2
        if c.largeur <= LARGEUR:
            cx = -(LARGEUR - c.largeur) / 2
        else:
            cx = max(0, min(cx, c.largeur - LARGEUR))
        if c.hauteur <= HAUTEUR:
            cy = -(HAUTEUR - c.hauteur) / 2
        else:
            cy = max(0, min(cy, c.hauteur - HAUTEUR))
        return cx, cy

    def descendre(self):
        """Transition vers la carte suivante."""
        self.etat = "transition"
        self.banniere = None
        suivante = self.numero + 1
        self.texte_transition = f"Tu descends l'escalier...\n\n{CARTES[suivante]['nom']}"
        self.carte.liberer()                       # on libère l'ancienne carte
        self.planifier(1500, lambda: self.arriver(suivante))

    def arriver(self, numero):
        self.charger_carte(numero)
        self.heros.hp = min(self.heros.hp + SOIN_ETAGE, self.heros.hp_max)
        self.heros.potions += POTIONS_ETAGE
        self.afficher(f"Tu reprends ton souffle : +{SOIN_ETAGE} PV et +{POTIONS_ETAGE} potion" + ("s" if POTIONS_ETAGE > 1 else "") + ". "
                      + self.carte.intro)

    # ------------------------------------------------------------------
    #  Combat
    # ------------------------------------------------------------------
    def lancer_combat(self, monstre):
        self.etat = "combat"
        self.tour_joueur = False
        self.monstre = monstre
        # petit flash d'apparition (blanc puis noir), puis la scène de combat
        self.flash_actif = True
        self.flash_debut = self.temps
        self.planifier(180, self.commencer_combat)

    def commencer_combat(self):
        self.flash_actif = False
        self.tour_joueur = True
        self.afficher(f"{self.monstre.nom} surgit de l'ombre !" if self.monstre.nom != "Ifrit"
                      else "Ifrit, le seigneur du feu, te barre la route !")

    def clignoter(self, cle):
        self.clignote[cle] = self.temps + 120

    def peut_agir(self):
        return self.etat == "combat" and self.tour_joueur

    def action_attaquer(self):
        if not self.peut_agir():
            return
        self.tour_joueur = False
        self.afficher(self.heros.attaquer(self.monstre))
        self.clignoter("monstre")
        if not self.monstre.est_vivant():
            self.planifier(500, self.victoire)
        else:
            self.planifier(800, self.tour_monstre)

    def action_potion(self):
        if not self.peut_agir():
            return
        if self.heros.potions <= 0:
            self.afficher(self.heros.utiliser_potion())      # "plus de potions", le tour n'est pas perdu
            return
        if self.heros.hp >= self.heros.hp_max:
            self.afficher(f"{self.heros.nom} a déjà tous ses PV !")
            return
        self.tour_joueur = False
        self.afficher(self.heros.utiliser_potion())
        self.planifier(800, self.tour_monstre)

    def action_fuir(self):
        if not self.peut_agir():
            return
        if self.monstre.nom == "Ifrit":
            self.afficher("Impossible de fuir devant Ifrit !")
            return
        self.tour_joueur = False
        if random() < 0.6:
            self.afficher(f"{self.heros.nom} réussit à s'enfuir !")
            self.planifier(700, self.fin_combat)
        else:
            self.afficher(f"{self.heros.nom} n'arrive pas à fuir !")
            self.planifier(800, self.tour_monstre)

    def tour_monstre(self):
        if self.etat != "combat":
            return
        self.afficher(self.monstre.attaquer(self.heros))
        self.clignoter("heros")
        if not self.heros.est_vivant():
            self.planifier(600, self.defaite)
        else:
            self.tour_joueur = True

    def victoire(self):
        h = self.heros
        message = f"{h.nom} a vaincu {self.monstre.nom} !"
        if self.monstre.nom == "Ifrit":
            self.boss_vaincu = True
            self.afficher(message)
            self.fin_du_jeu("VICTOIRE !", f"Bravo {h.nom}, Ifrit est vaincu !")
            return
        h.hp = min(h.hp + 10, h.hp_max)
        message += f" +{self.monstre.xp} XP (+10 PV)"
        if random() < PROBA_POTION:
            h.potions += 1
            message += " Il laisse tomber une potion !"
        self.afficher(message)
        delai = 1300
        niveaux = h.gagner_xp(self.monstre.xp)
        if niveaux:
            self.afficher(f"NIVEAU {h.niveau} ! PV max {h.hp_max}, attaque {h.attaque_totale()}.")
            self.afficher_banniere([f"Niveau {h.niveau} !",
                                    f"PV max +{PV_PAR_NIVEAU * niveaux}    "
                                    f"Attaque +{ATTAQUE_PAR_NIVEAU * niveaux}"], 2400)
            delai = 2400
        self.planifier(delai, self.fin_combat)

    def defaite(self):
        self.fin_du_jeu("GAME OVER", f"{self.heros.nom} est tombé au combat...")

    def fin_combat(self):
        """Retour à l'exploration."""
        self.monstre = None
        self.pas_depuis_combat = 0
        self.etat = "explore"

    def fin_du_jeu(self, titre, sous_titre):
        self.etat = "fin"
        self.banniere = None
        self.titre_fin = titre
        self.sous_titre_fin = sous_titre
        self.detail_fin = (f"Niveau {self.heros.niveau}   -   "
                           f"{self.coffres_ouverts}/{self.total_coffres} coffres ouverts")
        print("Joyeux anniversaire mon Papounet ! J'espère que ça t'aura plu !")

    # ------------------------------------------------------------------
    #  Dessin
    # ------------------------------------------------------------------
    def dessiner(self):
        if self.etat == "explore":
            self.dessiner_exploration()
            self.dessiner_banniere()
        elif self.etat == "transition":
            self.dessiner_transition()
        elif self.etat in ("combat", "fin"):
            if self.etat == "combat" and self.flash_actif:
                blanc = self.temps - self.flash_debut < 90
                self.vue.fill((255, 255, 255) if blanc else (0, 0, 0))
            else:
                self.dessiner_combat()
                if self.etat == "fin":
                    self.dessiner_fin()
                else:
                    self.dessiner_banniere()
        self.ecran.blit(self.vue, (0, 0))
        self.dessiner_panneau()

    def texte(self, police, texte, couleur, x, y, ancrage="gauche"):
        image = police.render(texte, True, couleur)
        if ancrage == "droite":
            x -= image.get_width()
        elif ancrage == "centre":
            x -= image.get_width() // 2
        self.vue.blit(image, (int(x), int(y)))

    def afficher_banniere(self, lignes, duree=3000):
        """Affiche un petit encadré d'information pendant `duree` millisecondes."""
        self.banniere = (lignes, self.temps + duree)

    def dessiner_banniere(self):
        if not self.banniere:
            return
        lignes, fin = self.banniere
        if self.temps >= fin:
            self.banniere = None
            return
        largeur = max(self.police_gras.size(ligne)[0] for ligne in lignes) + 50
        largeur = max(largeur, self.police_moyenne.size(lignes[0])[0] + 50)
        hauteur = 22 + 28 * len(lignes)
        x, y = (LARGEUR - largeur) // 2, 108
        fond = pygame.Surface((largeur, hauteur), pygame.SRCALPHA)
        fond.fill((10, 10, 30, 220))
        self.vue.blit(fond, (x, y))
        pygame.draw.rect(self.vue, (255, 215, 90), (x, y, largeur, hauteur), 2)
        self.texte(self.police_moyenne, lignes[0], (255, 215, 90), LARGEUR // 2, y + 8, "centre")
        for i, ligne in enumerate(lignes[1:]):
            self.texte(self.police_gras, ligne, (255, 255, 255), LARGEUR // 2, y + 40 + 26 * i, "centre")

    def dessiner_exploration(self):
        c = self.carte
        cx, cy = self.camera()
        self.vue.fill((0, 0, 0))
        self.vue.blit(c.image, (int(round(-cx)), int(round(-cy))))
        # --- les coffres (un petit scintillement signale ceux qui sont encore fermés) ---
        for coffre in c.coffres:
            px, py = c.en_pixels(coffre.pos)
            sprite = c.sprites_coffre["ouvert" if coffre.ouvert else "ferme"]
            sx = int(px - cx - sprite.get_width() / 2)
            sy = int(py - cy - sprite.get_height() / 2)
            self.vue.blit(sprite, (sx, sy))
            if not coffre.ouvert and (self.temps // 250) % 4 != 0:
                pygame.draw.rect(self.vue, (255, 255, 200), (sx + sprite.get_width() - 6, sy - 8, 2, 8))
                pygame.draw.rect(self.vue, (255, 255, 200), (sx + sprite.get_width() - 9, sy - 5, 8, 2))
        # --- l'escalier : cercle bleu (toujours visible, ou seulement de près selon la carte) ---
        if MONTRER_ESCALIER and c.sortie and c.indice != "jamais":
            sx, sy = c.en_pixels(c.sortie)
            proche = (sx - self.dep.x) ** 2 + (sy - self.dep.y) ** 2 <= RAYON_INDICE ** 2
            if c.indice == "toujours" or proche:
                rayon = 12 + 3 * ((self.temps // 150) % 4)          # petit effet de pulsation
                pygame.draw.circle(self.vue, (102, 204, 255),
                                   (int(sx - cx), int(sy - cy)), rayon, 3)
        image = self.images[self.dep.regard]
        self.vue.blit(image, (int(self.dep.x - cx - image.get_width() / 2),
                              int(self.dep.y - cy - image.get_height())))

    def dessiner_transition(self):
        self.vue.fill((0, 0, 0))
        lignes = self.texte_transition.split("\n")
        y = HAUTEUR // 2 - 15 * len(lignes)
        for ligne in lignes:
            self.texte(self.police_moyenne, ligne, (255, 255, 255), LARGEUR // 2, y, "centre")
            y += 30

    def barre(self, x, y, largeur, valeur, maximum, couleur, hauteur=12):
        pygame.draw.rect(self.vue, (34, 34, 34), (x, y, largeur, hauteur))
        rempli = int(largeur * max(0, valeur) / maximum)
        if rempli > 0:
            pygame.draw.rect(self.vue, couleur, (x, y, rempli, hauteur))
        pygame.draw.rect(self.vue, (255, 255, 255), (x, y, largeur, hauteur), 1)

    def dessiner_combat(self):
        v = self.vue
        h = self.heros
        v.fill((20, 20, 43))
        pygame.draw.rect(v, (90, 42, 10), (0, 360, LARGEUR, HAUTEUR - 360))
        pygame.draw.rect(v, (200, 100, 30), (0, 360, LARGEUR, 6))
        # héros
        if self.temps >= self.clignote["heros"]:
            image = self.images["heros_combat"]
            v.blit(image, (130 - image.get_width() // 2, 400 - image.get_height()))
        self.texte(self.police_gras, f"{h.nom}   Niv {h.niveau}", (255, 255, 255), 30, 12)
        self.barre(30, 36, 200, h.hp, h.hp_max, (60, 200, 74))
        self.texte(self.police, f"PV {max(0, h.hp)}/{h.hp_max}   Potions : {h.potions}",
                   (255, 255, 255), 30, 54)
        self.texte(self.police, f"Attaque {h.attaque_totale()}  ({h.arme})", (255, 255, 255), 30, 72)
        self.barre(30, 94, 200, h.xp, h.xp_necessaire(), (90, 160, 255), hauteur=8)
        self.texte(self.police, f"XP {h.xp}/{h.xp_necessaire()}", (170, 200, 255), 240, 88)
        # monstre
        m = self.monstre
        if self.temps >= self.clignote["monstre"] and m.est_vivant():     # un monstre vaincu disparaît
            image = self.images[m.image]
            v.blit(image, (480 - image.get_width() // 2, 410 - image.get_height()))
        self.texte(self.police_gras, m.nom, (255, 255, 255), LARGEUR - 30, 12, "droite")
        self.barre(LARGEUR - 230, 36, 200, m.hp, m.hp_max, (210, 60, 60))
        self.texte(self.police, f"PV {max(0, m.hp)}/{m.hp_max}", (255, 255, 255),
                   LARGEUR - 30, 54, "droite")
        # boutons
        if self.etat == "combat":
            actif = self.peut_agir()
            for bouton in (self.btn_attaque, self.btn_potion, self.btn_fuite):
                bouton.dessiner(v, self.police_gras, actif)

    def dessiner_fin(self):
        voile = pygame.Surface((LARGEUR, HAUTEUR), pygame.SRCALPHA)
        voile.fill((0, 0, 0, 170))
        self.vue.blit(voile, (0, 0))
        self.texte(self.police_titre, self.titre_fin, (255, 255, 255),
                   LARGEUR // 2, HAUTEUR // 2 - 80, "centre")
        self.texte(self.police_moyenne, self.sous_titre_fin, (255, 255, 255),
                   LARGEUR // 2, HAUTEUR // 2 - 10, "centre")
        self.texte(self.police_gras, self.detail_fin, (255, 215, 90),
                   LARGEUR // 2, HAUTEUR // 2 + 35, "centre")
        self.btn_rejouer.dessiner(self.vue, self.police_gras)

    def decouper(self, texte, largeur_max):
        """Coupe un texte en lignes qui tiennent dans `largeur_max` pixels."""
        lignes = []
        for paragraphe in texte.split("\n"):
            ligne = ""
            for mot in paragraphe.split(" "):
                essai = (ligne + " " + mot).strip()
                if self.police.size(essai)[0] <= largeur_max:
                    ligne = essai
                else:
                    lignes.append(ligne)
                    ligne = mot
            lignes.append(ligne)
        return lignes

    def texte_info(self):
        """La ligne de statistiques affichée en haut du bandeau."""
        h = self.heros
        return (f" {h.nom}  Niv {h.niveau}   PV {max(0, h.hp)}/{h.hp_max}   "
                f"Attaque {h.attaque_totale()}   Potions {h.potions}   "
                f"XP {h.xp}/{h.xp_necessaire()}   |  {self.carte.nom}")

    def dessiner_panneau(self):
        self.ecran.fill((16, 16, 24), (0, HAUTEUR, LARGEUR, HAUTEUR_PANNEAU))
        self.ecran.fill((32, 32, 48), (0, HAUTEUR, LARGEUR, 28))
        self.ecran.blit(self.police_info.render(self.texte_info(), True, (255, 255, 255)),
                        (6, HAUTEUR + 6))
        lignes = []
        for message in self.log:
            lignes += self.decouper(message, LARGEUR - 20)
        y = HAUTEUR + 34
        for ligne in lignes[-4:]:
            self.ecran.blit(self.police.render(ligne, True, (220, 220, 220)), (10, y))
            y += 18

    def afficher(self, texte):
        self.log = (self.log + [texte])[-4:]


# =====================================================================
#  LANCEMENT
# =====================================================================
if __name__ == "__main__":
    nom = input("Entrez le nom de votre héros : ")
    Jeu(nom).lancer()
