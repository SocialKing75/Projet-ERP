<?php
// Customer
$customer = "https://customer.fidealis.com/";

// Clé compte
$accountKey = "";

// Ajout d'un utilisateur
$resellerCompany = "FIDEALIS";
$resellerFirstName = "Dan";
$resellerLastName = "Chicheportiche";
$resellerAddress = "8, rue Beaurepaire";
$resellerZipCode = "93500";
$resellerCity = "Pantin";
$resellerCountry = "France";
$resellerPhone = "+33180906050";
$resellerMail = "danchichepordhyhdrtiche@gmail.com";

// Ajout d'un dossier
$dossierType = "2"; //1:TH, 2:Fiche 1, 3:Fiche3
$dossierName = "test 010725";
$dossierAddress = "6 testflight 354";
$dossierApartment = "8";
$dossierFloor = "1er etage  C";
$dossierZipCode = "75000";
$dossierCity = "Paris";
$dossierCountry = "France";
$dossierPhone = "+33145656596789";
$dossierEmail = "jekgnjdfucr-t@gmail.com";
$dossierInformations = "Ce champs est libre pour des informations complementaires";
$dossierFiscalCode = "";

// Retour
$webhook = "https://webhook.site/33bd562f-d34d-4ff0-99e6-035a833415fc?callbackWithoutFiles=1&password=testtesttest&mavariable=bonjour9";

// Lien
$link = $customer."dossiers?referrer=mobile".
                    "&accountKeyHash=".urlencode(SHA1($accountKey)).
                    "&lg=fr_FR".
                    "&resellerCompany=".urlencode($resellerCompany).
                    "&resellerFirstName=".urlencode($resellerFirstName).
                    "&resellerLastName=".urlencode($resellerLastName).
                    "&resellerAddress=".urlencode($resellerAddress).
                    "&resellerZipCode=".urlencode($resellerZipCode).
                    "&resellerCity=".urlencode($resellerCity).
                    "&resellerCountry=".urlencode($resellerCountry).
                    "&resellerPhone=".urlencode($resellerPhone).
                    "&resellerMail=".urlencode($resellerMail).
                    "&resellerApeCode=".urlencode($resellerApeCode).
                    "&resellerSiretNumber=".urlencode($resellerSiretNumber).
                    "&resellerTvaNumber=".urlencode($resellerTvaNumber).
                    "&dossierType=".urlencode($dossierType).
                    "&dossierName=".urlencode($dossierName).
                    "&dossierAddress=".urlencode($dossierAddress).
                    "&dossierApartment=".urlencode($dossierApartment).
                    "&dossierFloor=".urlencode($dossierFloor).
                    "&dossierZipCode=".urlencode($dossierZipCode).
                    "&dossierCity=".urlencode($dossierCity).
                    "&dossierCountry=".urlencode($dossierCountry).
                    "&dossierPhone=".urlencode($dossierPhone).
                    "&dossierEmail=".urlencode($dossierEmail).
                    "&dossierFiscalCode=".urlencode($dossierFiscalCode).
                    "&dossierInformations=".urlencode($dossierInformations).
                    "&webhook=".urlencode($webhook);

echo '<a href="'.$link.'" target="_blank">Ouvrir avec ConstApp</a>';

echo "<br />\n".$link;
?>