import streamlit as st
import json
import pandas as pd
from datetime import datetime, timedelta
import os
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import urllib.parse
import base64
from PIL import Image
import tempfile

# Configuration de la page
st.set_page_config(
    page_title="Gestion Livraisons Automobile",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# CSS pour masquer le sidebar par défaut
st.markdown("""
    <style>
        .css-1d391kg {display: none}
        .main > div:first-child {padding-top: 0}
    </style>
""", unsafe_allow_html=True)

# Initialisation des données
def load_data():
    if 'clients' not in st.session_state:
        try:
            with open('clients.json', 'r') as f:
                st.session_state.clients = json.load(f)
        except FileNotFoundError:
            st.session_state.clients = {}
    
    if 'commandes' not in st.session_state:
        try:
            with open('commandes.json', 'r') as f:
                st.session_state.commandes = json.load(f)
        except FileNotFoundError:
            st.session_state.commandes = []
    
    if 'livraisons' not in st.session_state:
        try:
            with open('livraisons.json', 'r') as f:
                st.session_state.livraisons = json.load(f)
        except FileNotFoundError:
            st.session_state.livraisons = []
    
    if 'prix_jour' not in st.session_state:
        try:
            with open('prix_jour.json', 'r') as f:
                st.session_state.prix_jour = json.load(f)
        except FileNotFoundError:
            st.session_state.prix_jour = {}
    
    if 'panier' not in st.session_state:
        st.session_state.panier = []

def save_data():
    with open('clients.json', 'w') as f:
        json.dump(st.session_state.clients, f, indent=4)
    with open('commandes.json', 'w') as f:
        json.dump(st.session_state.commandes, f, indent=4)
    with open('livraisons.json', 'w') as f:
        json.dump(st.session_state.livraisons, f, indent=4)
    with open('prix_jour.json', 'w') as f:
        json.dump(st.session_state.prix_jour, f, indent=4)

def generer_bon_pdf(commande_id, client_id, details_commande, montant_paye, quantites_livrees, prix_jour):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    
    # En-tête
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, 750, "BON DE LIVRAISON DÉTAILLÉ")
    c.drawString(100, 730, f"N°: {commande_id}")
    c.drawString(100, 710, f"Date: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    
    # Informations client
    c.setFont("Helvetica-Bold", 12)
    c.drawString(100, 680, "CLIENT:")
    c.setFont("Helvetica", 12)
    client = st.session_state.clients[client_id]
    c.drawString(100, 660, f"Nom: {client['nom']}")
    c.drawString(100, 640, f"Téléphone: {client['telephone']}")
    c.drawString(100, 620, f"Adresse: {client['adresse']}")
    
    # Détails commande
    c.setFont("Helvetica-Bold", 12)
    c.drawString(100, 580, "DÉTAILS DE LA COMMANDE:")
    
    # En-têtes du tableau
    c.drawString(100, 560, "Produit")
    c.drawString(200, 560, "Cmd")
    c.drawString(250, 560, "Livré")
    c.drawString(320, 560, "Prix Unit.")
    c.drawString(400, 560, "Total Cmd")
    c.drawString(480, 560, "Total Livré")
    
    y_position = 540
    total_commande = 0
    total_livre = 0
    c.setFont("Helvetica", 10)
    
    for i, produit in enumerate(details_commande):
        qte_cmd = produit['quantite']
        qte_liv = quantites_livrees[i] if i < len(quantites_livrees) else 0
        
        # Récupérer le prix du jour pour ce produit
        type_viande = produit['type_viande']
        morceau = produit['morceau']
        prix_unit = prix_jour.get(type_viande, {}).get(morceau, 0)
        
        total_cmd = qte_cmd * prix_unit
        total_liv = qte_liv * prix_unit
        
        c.drawString(100, y_position, f"{type_viande} {morceau}")
        c.drawString(200, y_position, str(qte_cmd))
        c.drawString(250, y_position, str(qte_liv))
        c.drawString(320, y_position, f"{prix_unit} DH")
        c.drawString(400, y_position, f"{total_cmd} DH")
        c.drawString(480, y_position, f"{total_liv} DH")
        
        total_commande += total_cmd
        total_livre += total_liv
        y_position -= 20
    
    # Totaux
    c.setFont("Helvetica-Bold", 12)
    c.drawString(350, y_position - 20, f"TOTAL COMMANDE: {total_commande} DH")
    c.drawString(350, y_position - 40, f"TOTAL LIVRÉ: {total_livre} DH")
    c.drawString(350, y_position - 60, f"MONTANT PAYÉ: {montant_paye} DH")
    c.drawString(350, y_position - 80, f"RESTE À PAYER: {total_livre - montant_paye} DH")
    
    # Signature
    c.drawString(100, y_position - 120, "Signature client: ________________________")
    c.drawString(100, y_position - 140, "Signature livreur: ________________________")
    
    c.save()
    buffer.seek(0)
    return buffer

def get_client_name(client_id):
    """Fonction sécurisée pour obtenir le nom d'un client"""
    if client_id in st.session_state.clients:
        return st.session_state.clients[client_id]['nom']
    else:
        return f"Client inconnu ({client_id})"

def get_whatsapp_link(telephone, message):
    """Génère un lien WhatsApp avec un message prédéfini"""
    # Nettoyer le numéro de téléphone (enlever les espaces, les tirets, etc.)
    telephone_clean = ''.join(filter(str.isdigit, telephone))
    
    # Encoder le message pour l'URL
    message_encoded = urllib.parse.quote(message)
    
    # Créer le lien WhatsApp
    whatsapp_link = f"https://wa.me/{telephone_clean}?text={message_encoded}"
    return whatsapp_link

def generer_message_whatsapp(commande_id, client_id, details_commande, montant_paye, quantites_livrees, prix_jour):
    """Génère un message WhatsApp détaillé avec tous les produits"""
    client = st.session_state.clients[client_id]
    
    message = f"BON DE LIVRAISON #{commande_id}\n\n"
    message += f"Client: {client['nom']}\n"
    message += f"Date: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n\n"
    message += "DÉTAILS DE LA COMMANDE:\n\n"
    
    total_livre = 0
    for i, produit in enumerate(details_commande):
        qte_liv = quantites_livrees[i] if i < len(quantites_livrees) else 0
        if qte_liv > 0:
            # Récupérer le prix du jour pour ce produit
            type_viande = produit['type_viande']
            morceau = produit['morceau']
            prix_unit = prix_jour.get(type_viande, {}).get(morceau, 0)
            
            total_produit = qte_liv * prix_unit
            total_livre += total_produit
            message += f"• {qte_liv} x {type_viande} {morceau} - {prix_unit} DH/unité = {total_produit} DH\n"
    
    message += f"\n*TOTAL LIVRÉ:* {total_livre} DH\n"
    message += f"MONTANT PAYÉ: {montant_paye} DH\n"
    message += f"RESTE À PAYER: {total_livre - montant_paye} DH\n\n"
    message += "Merci pour votre confiance! 🙏"
    
    return message

# Chargement des données
load_data()

# Interface principale avec onglets en haut
st.title("🚚 Gestion des Livraisons Automobile")

# Menu de navigation avec onglets
tab1, tab2, tab3, tab4 = st.tabs(["📋 Clients", "📦 Commandes", "💰 Prix du Jour", "🚚 Livraisons"])

with tab1:
    st.header("📋 Gestion des Clients")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        with st.expander("➕ Nouveau Client", expanded=True):
            with st.form("nouveau_client"):
                nom = st.text_input("Nom complet*")
                telephone = st.text_input("Téléphone*")
                email = st.text_input("Email")
                adresse = st.text_area("Adresse complète*")
                
                submitted = st.form_submit_button("Enregistrer le client")
                
                if submitted:
                    if nom and telephone and adresse:
                        client_id = f"CL{datetime.now().strftime('%Y%m%d%H%M%S')}"
                        st.session_state.clients[client_id] = {
                            "nom": nom,
                            "telephone": telephone,
                            "email": email,
                            "adresse": adresse,
                            "solde": 0.0,
                            "date_creation": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        }
                        save_data()
                        st.success(f"Client {nom} enregistré avec ID: {client_id}")
                        st.rerun()
                    else:
                        st.error("Veuillez remplir les champs obligatoires (*)")
    
    with col2:
        st.subheader("Liste des Clients")
        if st.session_state.clients:
            for client_id, client in st.session_state.clients.items():
                with st.expander(f"{client['nom']} - {client['telephone']}"):
                    st.write(f"*Email:* {client.get('email', 'N/A')}")
                    st.write(f"*Adresse:* {client['adresse']}")
                    st.write(f"*Solde:* {client['solde']} DH")
                    
                    if st.button("🗑 Supprimer", key=f"del_{client_id}"):
                        del st.session_state.clients[client_id]
                        # Supprimer aussi les commandes associées à ce client
                        st.session_state.commandes = [cmd for cmd in st.session_state.commandes if cmd['client_id'] != client_id]
                        save_data()
                        st.success(f"Client {client['nom']} supprimé avec succès!")
                        st.rerun()
        else:
            st.info("Aucun client enregistré")

with tab2:
    st.header("📦 Gestion des Commandes")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        with st.expander("➕ Nouvelle Commande", expanded=True):
            date_livraison = st.date_input("Date de livraison prévue", 
                                         min_value=datetime.now().date() + timedelta(days=1),
                                         value=datetime.now().date() + timedelta(days=1))
            
            # Section pour ajouter des produits au panier sous forme de tableau
            st.subheader("Produits à commander")
            
            # Tableau pour le poulet
            st.write("*Poulet*")
            poulet_produits = ["ailes جَنَاح", "pilons فَخْذ", "foies كَبِد", "chawarma شاوارما","poitrine صدر"]
            poulet_data = []
            
            for produit in poulet_produits:
                poulet_data.append({
                    "Produit": produit,
                    "Quantité": 0
                })
            
            df_poulet = pd.DataFrame(poulet_data)
            edited_df_poulet = st.data_editor(df_poulet, 
                                             key="poulet_editor",
                                             num_rows="fixed",
                                             column_config={
                                                 "Quantité": st.column_config.NumberColumn(min_value=0)
                                             })
            
            # Tableau pour la dinde
            st.write("*Dinde*")
            dinde_produits = ["Fillet فيلي  " ,"pilons فَخْذ","blanc بلونكيت", "cuisses كويس","gorges الاعناق",  "nuggets نوغيت", "saucisse صوصيس"]
            dinde_data = []
            
            for produit in dinde_produits:
                dinde_data.append({
                    "Produit": produit,
                    "Quantité": 0
                })
            
            df_dinde = pd.DataFrame(dinde_data)
            edited_df_dinde = st.data_editor(df_dinde, 
                                            key="dinde_editor",
                                            num_rows="fixed",
                                            column_config={
                                                "Quantité": st.column_config.NumberColumn(min_value=0)
                                            })
            
            # Formulaire principal pour la commande
            with st.form("nouvelle_commande_form"):
                if not st.session_state.clients:
                    st.warning("Aucun client enregistré. Veuillez d'abord ajouter des clients.")
                else:
                    client_id = st.selectbox("Client*", 
                                            options=list(st.session_state.clients.keys()),
                                            format_func=lambda x: f"{st.session_state.clients[x]['nom']} - {st.session_state.clients[x]['telephone']}",
                                            key="client_select")
                    
                    notes = st.text_area("Notes spéciales", key="notes_area")
                    
                    submitted = st.form_submit_button("✅ Enregistrer la commande")
                    
                    if submitted:
                        if not client_id:
                            st.error("Veuillez sélectionner un client")
                        else:
                            # Ajouter les produits du poulet
                            produits_commande = []
                            for index, row in edited_df_poulet.iterrows():
                                if row['Quantité'] > 0:
                                    produits_commande.append({
                                        "type_viande": "poulet",
                                        "morceau": row['Produit'],
                                        "quantite": row['Quantité']
                                    })
                            
                            # Ajouter les produits de la dinde
                            for index, row in edited_df_dinde.iterrows():
                                if row['Quantité'] > 0:
                                    produits_commande.append({
                                        "type_viande": "dinde",
                                        "morceau": row['Produit'],
                                        "quantite": row['Quantité']
                                    })
                            
                            if not produits_commande:
                                st.error("Veuillez ajouter au moins un produit avec une quantité > 0")
                            else:
                                commande_id = f"CMD{datetime.now().strftime('%Y%m%d%H%M%S')}"
                                
                                nouvelle_commande = {
                                    "id": commande_id,
                                    "client_id": client_id,
                                    "date_commande": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                    "date_livraison_prevue": date_livraison.strftime('%Y-%m-%d'),
                                    "produits": produits_commande,
                                    "statut": "en_attente",
                                    "notes": notes,
                                    "total_commande": 0,  # Calculé plus tard avec les prix du jour
                                    "cout_achat": 0  # Calculé plus tard
                                }
                                
                                st.session_state.commandes.append(nouvelle_commande)
                                save_data()
                                st.success(f"Commande #{commande_id} enregistrée pour {st.session_state.clients[client_id]['nom']}")
                                st.rerun()
    
    with col2:
        st.subheader("Commandes existantes")
        
        # Trier les commandes par date de livraison
        commandes_triees = sorted(st.session_state.commandes, 
                                 key=lambda x: x['date_livraison_prevue'])
        
        if commandes_triees:
            # Grouper les commandes par date
            commandes_par_date = {}
            for cmd in commandes_triees:
                date = cmd['date_livraison_prevue']
                if date not in commandes_par_date:
                    commandes_par_date[date] = []
                commandes_par_date[date].append(cmd)
            
            # Afficher les commandes groupées par date
            for date, commandes in commandes_par_date.items():
                with st.expander(f"📅 Livraison du {date}"):
                    for i, cmd in enumerate(commandes):
                        client_name = get_client_name(cmd['client_id'])
                        with st.expander(f"#{cmd['id']} - {client_name} - {cmd['statut']}"):
                            st.write("*Produits:*")
                            for prod in cmd['produits']:
                                st.write(f"- {prod['quantite']} x {prod['type_viande']} {prod['morceau']}")
                            
                            col_btn1, col_btn2, col_btn3 = st.columns(3)
                            
                            with col_btn1:
                                if st.button(f"✏ Modifier", key=f"mod_cmd_{cmd['id']}"):
                                    st.session_state.edit_commande_id = cmd['id']
                                    st.rerun()
                            
                            with col_btn2:
                                if st.button(f"🗑 Supprimer", key=f"del_cmd_{cmd['id']}"):
                                    # Trouver l'index de la commande
                                    index = next((i for i, c in enumerate(st.session_state.commandes) if c['id'] == cmd['id']), -1)
                                    if index != -1:
                                        st.session_state.commandes.pop(index)
                                        save_data()
                                        st.success("Commande supprimée!")
                                        st.rerun()
                            
                            with col_btn3:
                                if cmd['statut'] == 'en_attente' and st.button(f"✅ Préparer", key=f"prep_cmd_{cmd['id']}"):
                                    # Trouver l'index de la commande
                                    index = next((i for i, c in enumerate(st.session_state.commandes) if c['id'] == cmd['id']), -1)
                                    if index != -1:
                                        st.session_state.commandes[index]['statut'] = 'en_cours'
                                        save_data()
                                        st.success("Commande marquée comme prête!")
                                        st.rerun()
        else:
            st.info("Aucune commande enregistrée")
            
        # Modification de commande
        if 'edit_commande_id' in st.session_state:
            # Trouver la commande à modifier
            commande = next((c for c in st.session_state.commandes if c['id'] == st.session_state.edit_commande_id), None)
            if commande:
                with st.expander("✏ Modification de commande", expanded=True):
                    modifier_commande(commande)

with tab3:
    st.header("💰 Prix du Jour")
    
    date_prix = st.date_input("Date des prix", value=datetime.now().date(), key="date_prix_select")
    date_str = date_prix.strftime('%Y-%m-%d')
    
    # Initialiser les prix du jour s'ils n'existent pas
    if date_str not in st.session_state.prix_jour:
        st.session_state.prix_jour[date_str] = {
            "poulet": {
                "ailes جَنَاح": 0, 
                "pilons فَخْذ": 0, 
                "foies كَبِد": 0, 
                "chawarma شاوارما": 0,
                "poitrine صدر": 0
            },
            "dinde": {
                "Fillet فيلي": 0,
                "pilons فَخْذ": 0,
                "blanc بلونكيت": 0, 
                "cuisses كويس": 0,
                "gorges الاعناق": 0,  
                "nuggets نوغيت": 0, 
                "saucisse صوصيس": 0
            }
        }
    
    prix_du_jour = st.session_state.prix_jour[date_str]
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Poulet")
        for morceau in ["ailes جَنَاح", "pilons فَخْذ", "foies كَبِد", "chawarma شاوارما", "poitrine صدر"]:
            prix_du_jour["poulet"][morceau] = st.number_input(
                f"Prix {morceau} (DH)",
                min_value=0.0,
                value=float(prix_du_jour["poulet"].get(morceau, 0)),
                key=f"poulet_{morceau}_{date_str}"
            )
    
    with col2:
        st.subheader("Dinde")
        for morceau in ["Fillet فيلي", "pilons فَخْذ", "blanc بلونكيت", "cuisses كويس", "gorges الاعناق", "nuggets نوغيت", "saucisse صوصيس"]:
            prix_du_jour["dinde"][morceau] = st.number_input(
                f"Prix {morceau} (DH)",
                min_value=0.0,
                value=float(prix_du_jour["dinde"].get(morceau, 0)),
                key=f"dinde_{morceau}_{date_str}"
            )
    
    if st.button("💾 Enregistrer les prix du jour"):
        st.session_state.prix_jour[date_str] = prix_du_jour
        save_data()
        st.success("Prix du jour enregistrés avec succès!")
        
        # Mettre à jour le total des commandes pour cette date
        for commande in st.session_state.commandes:
            if commande['date_livraison_prevue'] == date_str:
                total_commande = 0
                for produit in commande['produits']:
                    type_viande = produit['type_viande']
                    morceau = produit['morceau']
                    quantite = produit['quantite']
                    prix = prix_du_jour.get(type_viande, {}).get(morceau, 0)
                    total_commande += quantite * prix
                commande['total_commande'] = total_commande
        
        save_data()
        st.success("Totaux des commandes mis à jour!")

with tab4:
    st.header("🚚 Livraisons du Jour")
    
    date_livraison = st.date_input("Date de livraison", value=datetime.now().date(), key="date_livraison_select")
    date_str = date_livraison.strftime('%Y-%m-%d')
    
    # Vérifier si les prix du jour existent
    if date_str not in st.session_state.prix_jour:
        st.warning(f"⚠️ Les prix du {date_str} n'ont pas été définis. Veuillez les définir dans l'onglet 'Prix du Jour'.")
        prix_du_jour = {
            "poulet": {
                "ailes جَنَاح": 0, 
                "pilons فَخْذ": 0, 
                "foies كَبِد": 0, 
                "chawarma شاوارما": 0,
                "poitrine صدر": 0
            },
            "dinde": {
                "Fillet فيلي": 0,
                "pilons فَخْذ": 0,
                "blanc بلونكيت": 0, 
                "cuisses كويس": 0,
                "gorges الاعناق": 0,  
                "nuggets نوغيت": 0, 
                "saucisse صوصيس": 0
            }
        }
    else:
        prix_du_jour = st.session_state.prix_jour[date_str]
    
    commandes_a_livrer = [cmd for cmd in st.session_state.commandes 
                         if cmd['date_livraison_prevue'] == date_str
                         and cmd['statut'] in ['en_attente', 'partiellement_livre', 'en_cours']]
    
    if commandes_a_livrer:
        for commande in commandes_a_livrer:
            client_name = get_client_name(commande['client_id'])
            client_telephone = st.session_state.clients[commande['client_id']]['telephone']
            
            with st.expander(f"Commande #{commande['id']} - {client_name} - {commande['statut']}", expanded=True):
                st.write("**Produits commandés:**")
                
                # Afficher les produits sous forme de tableau avec les prix du jour
                produits_data = []
                for produit in commande['produits']:
                    type_viande = produit['type_viande']
                    morceau = produit['morceau']
                    quantite = produit['quantite']
                    prix = prix_du_jour.get(type_viande, {}).get(morceau, 0)
                    total = quantite * prix
                    
                    produits_data.append({
                        "Type": type_viande,
                        "Morceau": morceau,
                        "Quantité commandée": quantite,
                        "Prix unitaire": f"{prix} DH",
                        "Total": f"{total} DH"
                    })
                
                st.dataframe(pd.DataFrame(produits_data), use_container_width=True)
                st.write(f"**Total commande:** {commande.get('total_commande', 0)} DH")
                
                # Formulaire de livraison
                with st.form(f"livraison_form_{commande['id']}"):
                    st.write("**Détails livraison:**")
                    quantites_livrees = []
                    
                    for i, produit in enumerate(commande['produits']):
                        qte_livree = st.number_input(
                            f"Quantité livrée - {produit['morceau']}",
                            min_value=0,
                            max_value=produit['quantite'],
                            value=produit.get('quantite_livree', produit['quantite']),
                            key=f"liv_{commande['id']}_{i}"
                        )
                        quantites_livrees.append(qte_livree)
                    
                    montant_paye = st.number_input(
                        "Montant payé (DH)",
                        min_value=0.0,
                        max_value=float(commande.get('total_commande', 0)),
                        value=float(commande.get('montant_paye', 0)),
                        key=f"pay_{commande['id']}"
                    )
                    
                    submitted = st.form_submit_button("📦 Enregistrer la livraison")
                    
                    if submitted:
                        for i, produit in enumerate(commande['produits']):
                            produit['quantite_livree'] = quantites_livrees[i]
                        
                        commande['montant_paye'] = montant_paye
                        commande['date_livraison_reelle'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        
                        total_livre = sum(quantites_livrees)
                        if total_livre == sum(p['quantite'] for p in commande['produits']):
                            commande['statut'] = 'livree'
                        elif total_livre > 0:
                            commande['statut'] = 'partiellement_livre'
                        else:
                            commande['statut'] = 'annulee'
                        
                        # Enregistrer dans l'historique des livraisons
                        livraison_id = f"LIV{datetime.now().strftime('%Y%m%d%H%M%S')}"
                        st.session_state.livraisons.append({
                            "id": livraison_id,
                            "commande_id": commande['id'],
                            "client_id": commande['client_id'],
                            "date_livraison": commande['date_livraison_reelle'],
                            "quantites_livrees": quantites_livrees,
                            "montant_paye": montant_paye,
                            "statut": commande['statut']
                        })
                        
                        # Mettre à jour le solde client
                        total_a_payer = 0
                        for i, produit in enumerate(commande['produits']):
                            type_viande = produit['type_viande']
                            morceau = produit['morceau']
                            prix = prix_du_jour.get(type_viande, {}).get(morceau, 0)
                            total_a_payer += quantites_livrees[i] * prix
                        
                        reste_a_payer = total_a_payer - montant_paye
                        st.session_state.clients[commande['client_id']]['solde'] += reste_a_payer
                        
                        save_data()
                        
                        # Générer le bon de livraison PDF
                        pdf_buffer = generer_bon_pdf(
                            commande['id'], 
                            commande['client_id'], 
                            commande['produits'], 
                            montant_paye, 
                            quantites_livrees,
                            prix_du_jour
                        )
                        
                        # Stocker le PDF dans la session pour téléchargement
                        st.session_state[f"pdf_{commande['id']}"] = pdf_buffer.getvalue()
                        
                        # Générer le message WhatsApp
                        message_whatsapp = generer_message_whatsapp(
                            commande['id'], 
                            commande['client_id'], 
                            commande['produits'], 
                            montant_paye, 
                            quantites_livrees,
                            prix_du_jour
                        )
                        
                        # Stocker le message WhatsApp dans la session
                        st.session_state[f"whatsapp_msg_{commande['id']}"] = message_whatsapp
                        
                        # Marquer que cette commande a été enregistrée
                        st.session_state[f"livraison_enregistree_{commande['id']}"] = True
                        
                        st.success("Livraison enregistrée avec succès!")
                
                # Afficher les boutons seulement après l'enregistrement
                if st.session_state.get(f"livraison_enregistree_{commande['id']}", False):
                    st.write("**Actions après enregistrement:**")
                    
                    pdf_buffer = io.BytesIO(st.session_state[f"pdf_{commande['id']}"])
                    message_whatsapp = st.session_state[f"whatsapp_msg_{commande['id']}"]
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # Bouton de téléchargement PDF
                        st.download_button(
                            label="📄 Télécharger le bon de livraison",
                            data=pdf_buffer,
                            file_name=f"bon_livraison_{commande['id']}.pdf",
                            mime="application/pdf",
                            key=f"dl_{commande['id']}",
                            use_container_width=True
                        )
                    
                    with col2:
                        # Bouton pour envoyer via WhatsApp
                        whatsapp_link = get_whatsapp_link(client_telephone, message_whatsapp)
                        st.markdown(
                            f'<a href="{whatsapp_link}" target="_blank" style="text-decoration: none;">'
                            f'<button style="background-color:#25D366; color:white; border:none; padding:10px 20px; border-radius:5px; cursor:pointer; width:100%;">'
                            f'📱 Envoyer via WhatsApp'
                            f'</button>'
                            f'</a>',
                            unsafe_allow_html=True
                        )
    else:
        st.info("Aucune livraison prévue pour aujourd'hui")

# Fonction pour modifier une commande
def modifier_commande(commande):
    """Modifier une commande existante"""
    
    st.write(f"Modification de la commande #{commande['id']}")
    
    # Sélection du client
    client_id = st.selectbox(
        "Client",
        options=list(st.session_state.clients.keys()),
        format_func=lambda x: f"{st.session_state.clients[x]['nom']} - {st.session_state.clients[x]['telephone']}",
        index=list(st.session_state.clients.keys()).index(commande['client_id']),
        key=f"mod_client_{commande['id']}"
    )
    
    # Date de livraison
    date_livraison = st.date_input(
        "Date de livraison prévue",
        value=datetime.strptime(commande['date_livraison_prevue'], '%Y-%m-%d').date(),
        key=f"mod_date_{commande['id']}"
    )
    
    # Modification des produits
    st.write("**Produits:**")
    
    # Séparer les produits par type
    produits_poulet = [p for p in commande['produits'] if p['type_viande'] == 'poulet']
    produits_dinde = [p for p in commande['produits'] if p['type_viande'] == 'dinde']
    
    # Tableau pour le poulet
    st.write("**Poulet**")
    poulet_data = []
    for produit in produits_poulet:
        poulet_data.append({
            "Produit": produit['morceau'],
            "Quantité": produit['quantite']
        })
    
    df_poulet = pd.DataFrame(poulet_data)
    edited_df_poulet = st.data_editor(df_poulet, 
                                     key=f"mod_poulet_{commande['id']}",
                                     num_rows="fixed",
                                     column_config={
                                         "Quantité": st.column_config.NumberColumn(min_value=0)
                                     })
    
    # Tableau pour la dinde
    st.write("**Dinde**")
    dinde_data = []
    for produit in produits_dinde:
        dinde_data.append({
            "Produit": produit['morceau'],
            "Quantité": produit['quantite']
        })
    
    df_dinde = pd.DataFrame(dinde_data)
    edited_df_dinde = st.data_editor(df_dinde, 
                                    key=f"mod_dinde_{commande['id']}",
                                    num_rows="fixed",
                                    column_config={
                                        "Quantité": st.column_config.NumberColumn(min_value=0)
                                    })
    
    # Notes
    notes = st.text_area(
        "Notes spéciales",
        value=commande.get('notes', ''),
        key=f"mod_notes_{commande['id']}"
    )
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("💾 Enregistrer les modifications", key=f"save_mod_{commande['id']}"):
            # Reconstruire la liste des produits
            nouveaux_produits = []
            
            # Ajouter les produits du poulet
            for index, row in edited_df_poulet.iterrows():
                if row['Quantité'] > 0:
                    nouveaux_produits.append({
                        "type_viande": "poulet",
                        "morceau": row['Produit'],
                        "quantite": row['Quantité']
                    })
            
            # Ajouter les produits de la dinde
            for index, row in edited_df_dinde.iterrows():
                if row['Quantité'] > 0:
                    nouveaux_produits.append({
                        "type_viande": "dinde",
                        "morceau": row['Produit'],
                        "quantite": row['Quantité']
                    })
            
            if not nouveaux_produits:
                st.error("Veuillez ajouter au moins un produit avec une quantité > 0")
            else:
                # Trouver l'index de la commande
                index = next((i for i, c in enumerate(st.session_state.commandes) if c['id'] == commande['id']), -1)
                if index != -1:
                    # Mettre à jour la commande
                    st.session_state.commandes[index]['client_id'] = client_id
                    st.session_state.commandes[index]['date_livraison_prevue'] = date_livraison.strftime('%Y-%m-%d')
                    st.session_state.commandes[index]['produits'] = nouveaux_produits
                    st.session_state.commandes[index]['notes'] = notes
                    
                    # Recalculer le total de la commande si les prix du jour existent
                    date_prix = st.session_state.commandes[index]['date_livraison_prevue']
                    if date_prix in st.session_state.prix_jour:
                        prix_du_jour = st.session_state.prix_jour[date_prix]
                        total_commande = 0
                        for produit in nouveaux_produits:
                            type_viande = produit['type_viande']
                            morceau = produit['morceau']
                            quantite = produit['quantite']
                            prix = prix_du_jour.get(type_viande, {}).get(morceau, 0)
                            total_commande += quantite * prix
                        st.session_state.commandes[index]['total_commande'] = total_commande
                    
                    save_data()
                    st.success("Commande modifiée avec succès!")
                    del st.session_state.edit_commande_id
                    st.rerun()
    
    with col2:
        if st.button("❌ Annuler", key=f"cancel_mod_{commande['id']}"):
            del st.session_state.edit_commande_id
            st.rerun()

# Fonction pour afficher les statistiques et l'historique
def afficher_statistiques():
    st.sidebar.header("📊 Statistiques")
    
    # Calculer les statistiques de base
    total_clients = len(st.session_state.clients)
    total_commandes = len(st.session_state.commandes)
    total_livraisons = len(st.session_state.livraisons)
    
    st.sidebar.metric("Clients", total_clients)
    st.sidebar.metric("Commandes", total_commandes)
    st.sidebar.metric("Livraisons", total_livraisons)
    
    # Afficher l'historique des livraisons récentes
    st.sidebar.header("📋 Historique récent")
    livraisons_recentes = sorted(st.session_state.livraisons, 
                                key=lambda x: x['date_livraison'], 
                                reverse=True)[:5]
    
    for liv in livraisons_recentes:
        client_name = get_client_name(liv['client_id'])
        st.sidebar.write(f"**{liv['id']}** - {client_name}")
        st.sidebar.write(f"Date: {liv['date_livraison']}")
        st.sidebar.write(f"Montant: {liv['montant_paye']} DH")
        st.sidebar.write("---")

# Afficher les statistiques dans la sidebar
afficher_statistiques()

# Pied de page
st.markdown("---")
st.markdown("""
    <div style='text-align: center; color: gray;'>
        Système de gestion des livraisons automobile © 2025 Powered by: ADEL
    </div>
""", unsafe_allow_html=True)

# Fonction pour sauvegarder les données périodiquement
if 'last_save' not in st.session_state:
    st.session_state.last_save = datetime.now()

if (datetime.now() - st.session_state.last_save).seconds > 300:  # Sauvegarde toutes les 5 minutes
    save_data()
    st.session_state.last_save = datetime.now()