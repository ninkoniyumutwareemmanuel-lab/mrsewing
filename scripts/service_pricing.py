"""Current starting-price guide backed only by the central commercial policy."""
from commercial_policy import model,money,timing,fabrics,combined

def pricing_model(service):
 c=model()
 rows=([{'id':r['id'],'label':r['label'],'display':'Starting from '+money(min(r['startingRwf'].values())),'status':'starting-only'}for r in c['ordinary']]if service in {'custom-tailoring','suits'}else[{'id':r['id'],'label':r['label'],'display':'Starting from '+money(r['startingRwf']),'status':'starting-only'}for r in c['alterations']]if service=='alterations'else[{'id':'assessment','label':'Service quotation','display':'Individual quotation required','status':'quotation-required'}])
 return {'heading':'Pricing','rows':rows,'notes':[c['startingPriceDisclaimer'],timing(service),fabrics()if service in {'custom-tailoring','suits'}else combined()if service in {'alterations','garment-care'}else'Confirm the service-specific arrangements.'],'quotationRoute':'/request/'+service+'/','numericServiceSchedulesVisible':True}
