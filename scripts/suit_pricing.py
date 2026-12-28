"""Ordinary Standard quality starting guides; historical numbered tiers are not mapped."""
from commercial_policy import model,starting,texts,inclusions

def catalogue():return model()
def rows(audience):return [{'quality':q,'twoPieceRwf':next(r for r in model()['ordinary']if r['id']=='two-piece')['startingRwf'][str(q)],'threePieceRwf':next(r for r in model()['ordinary']if r['id']=='three-piece')['startingRwf'][str(q)]}for q in model()['qualityOrder']]
def minimum(audience,key):return starting('two-piece'if key=='twoPieceRwf'else'three-piece')
def starting_text(audience):return texts()['policyMensStarting']
def compact_benefits(quality):return 'Confirm actual inclusions in your quotation'
def all_benefits():return inclusions()
def cleaning_benefits():return inclusions()
def gift_benefits():return inclusions()
