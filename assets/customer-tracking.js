/* One consented measurement controller. GTM is the only Google transport.
 * No contact/form text, measurements, photos, money or arbitrary URLs in events. */
(()=>{'use strict';
 if(window.MrCustomerTracking)return;
 const config={"externalEventsEnabled":true,"attribution":{"storage":"per-tab sessionStorage only after fresh measurement consent","ttlMs":86400000,"pendingEventTtlMs":1800000,"keys":["gclid","gbraid","wbraid","fbclid","utm_source","utm_medium","utm_campaign","utm_content","utm_term"]},"contact":{"telephone":"+250787411501","email":"mrsewingfashiondesigner@gmail.com","directionsURLs":["https://maps.app.goo.gl/qz1GzkBunkmzVKXQ6?g_st=ac"]},"publicReferrerPaths":["/","/about/","/collections/","/collections/designs/ivory-elegance-shawl-tuxedo-black-tie/","/collections/designs/midnight-black-double-breasted-gold/","/collections/designs/ms-005/","/collections/designs/ms-006/","/collections/designs/ms-029/","/collections/designs/ms-030/","/collections/designs/ms-031/","/collections/designs/ms-032/","/collections/designs/ms-033/","/collections/designs/ms-034/","/collections/designs/ms-035/","/collections/designs/ms-036/","/collections/designs/ms-069/","/collections/designs/ms-083/","/collections/designs/ms-096/","/collections/designs/ms-117/","/collections/designs/ms-139/","/collections/designs/ms-140/","/collections/designs/ms-141/","/collections/designs/ms-142/","/collections/designs/ms-143/","/collections/designs/ms-144/","/collections/designs/ms-145/","/collections/designs/ms-146/","/collections/designs/rose-elegance-suit/","/collections/designs/royal-blue-executive-womens-three-piece/","/collections/designs/sky-blue-elegance-suit/","/contact/","/faq/","/guides/fabrics/","/loyalty-program/","/measurements/","/mensuits/","/mensuits/double-breasted/","/mensuits/kaunda/","/mensuits/single-breasted/","/mensuits/three-piece/","/mensuits/tuxedos-formalwear/","/our-work/","/our-work/blue-jacket-black-trousers/","/our-work/cobalt-blue-suit/","/our-work/light-grey-and-navy/","/our-work/off-white-graduation-suit/","/our-work/soft-ivory-tailoring/","/referral-program/","/services/alterations/","/services/custom-tailoring/","/services/garment-care/","/services/mobile-fitting/","/services/vip/","/womensuits/","/womensuits/double-breasted/","/womensuits/single-breasted/","/womensuits/skirt-suits/","/womensuits/three-piece/","/suits/","/customer-information/","/delivery-and-collection/","/guides/fabrics/super/","/guides/fabrics/americano/","/guides/fabrics/wool/","/guides/fabrics/star/","/guides/fabrics/linen/","/guides/fabrics/polyester/","/guides/fabrics/cotton/","/clothing/mens-trousers/","/clothing/womens-trousers/","/clothing/mens-shirts/","/clothing/womens-shirts-blouses/","/clothing/complete-outfits/","/clothing/jackets-separates/","/uniforms-group-orders/","/faq/custom-tailoring/","/faq/wedding-tailoring/","/faq/graduation-tailoring/","/faq/mobile-fitting/","/faq/alterations/","/faq/express-tailoring/","/faq/garment-care/","/faq/collections-designs/","/faq/measurements-fittings/","/faq/prices-packages-payments/","/faq/booking-visiting/","/faq/production-delivery/","/faq/cancellations-changes/","/faq/privacy-photographs/","/faq/shirts-trousers-outfits/","/faq/fabrics-elegra/","/faq/patterned-special-fabrics/","/faq/offers-discounts-benefits/","/faq/loyalty-programme/","/faq/referral-programme/","/faq/terms-document-access/"],"gtm":{"containerId":"GTM-WHR49M4D","productionEnabled":true},"googleAds":{"enabled":true},"conversions":[{"event":"whatsapp_contact_click","enabled":true},{"event":"website_call_click","enabled":true},{"event":"appointment_confirmed","enabled":false},{"event":"directions_click","enabled":true},{"event":"quote_request_success","enabled":true},{"event":"lead_form_success","enabled":true}],"reporting":{"pages":{"/":{"id":"home","label":"Professional Tailor in Kigali","section":"home"},"/about/":{"id":"about","label":"About Mr Sewing Fashion","section":"about"},"/collections/":{"id":"collections","label":"Outfits \u2014 Suit & Clothing Designs","section":"collections"},"/collections/designs/ivory-elegance-shawl-tuxedo-black-tie/":{"id":"collections/designs/ivory-elegance-shawl-tuxedo-black-tie","label":"Ivory Elegance Shawl-Lapel Tuxedo \u2013 Black Tie Edition \u2014 Design","section":"collections","garment_id":"MS-148","garment_name":"Ivory Elegance Shawl-Lapel Tuxedo \u2013 Black Tie Edition"},"/collections/designs/midnight-black-double-breasted-gold/":{"id":"collections/designs/midnight-black-double-breasted-gold","label":"Midnight Black Double-Breasted Suit \u2013 Gold Edition \u2014 Design","section":"collections","garment_id":"MS-147","garment_name":"Midnight Black Double-Breasted Suit \u2013 Gold Edition"},"/collections/designs/ms-005/":{"id":"collections/designs/ms-005","label":"Off-White Graduation Suit \u2014 Front View \u2014 Design","section":"collections","garment_id":"MS-005","garment_name":"Off-White Graduation Suit"},"/collections/designs/ms-006/":{"id":"collections/designs/ms-006","label":"Off-White Graduation Suit \u2014 Side View \u2014 Design","section":"collections","garment_id":"MS-005","garment_name":"Off-White Graduation Suit"},"/collections/designs/ms-029/":{"id":"collections/designs/ms-029","label":"Kaunda Jacket Style Selection \u2014 Design","section":"collections","garment_id":"MS-029","garment_name":"Kaunda Jacket Style Selection"},"/collections/designs/ms-030/":{"id":"collections/designs/ms-030","label":"Black Short-Sleeved Kaunda Suit \u2014 Design","section":"collections","garment_id":"MS-030","garment_name":"Black Short-Sleeved Kaunda Suit"},"/collections/designs/ms-031/":{"id":"collections/designs/ms-031","label":"Black Stand-Collar Kaunda Suit \u2014 Design","section":"collections","garment_id":"MS-031","garment_name":"Black Stand-Collar Kaunda Suit"},"/collections/designs/ms-032/":{"id":"collections/designs/ms-032","label":"Burgundy Stand-Collar Kaunda Jacket \u2014 Design","section":"collections","garment_id":"MS-032","garment_name":"Burgundy Stand-Collar Kaunda Jacket"},"/collections/designs/ms-033/":{"id":"collections/designs/ms-033","label":"Teal Stand-Collar Kaunda Jacket \u2014 Design","section":"collections","garment_id":"MS-033","garment_name":"Teal Stand-Collar Kaunda Jacket"},"/collections/designs/ms-034/":{"id":"collections/designs/ms-034","label":"Light Blue Four-Pocket Kaunda Jacket \u2014 Design","section":"collections","garment_id":"MS-034","garment_name":"Light Blue Four-Pocket Kaunda Jacket"},"/collections/designs/ms-035/":{"id":"collections/designs/ms-035","label":"Navy Stand-Collar Kaunda Jacket \u2014 Design","section":"collections","garment_id":"MS-035","garment_name":"Navy Stand-Collar Kaunda Jacket"},"/collections/designs/ms-036/":{"id":"collections/designs/ms-036","label":"Cream Four-Pocket Kaunda Jacket \u2014 Design","section":"collections","garment_id":"MS-036","garment_name":"Cream Four-Pocket Kaunda Jacket"},"/collections/designs/ms-069/":{"id":"collections/designs/ms-069","label":"Cobalt Blue Suit \u2014 Design","section":"collections","garment_id":"MS-069","garment_name":"Cobalt Blue Suit"},"/collections/designs/ms-083/":{"id":"collections/designs/ms-083","label":"Blue Jacket, Dark Foundation \u2014 Design","section":"collections","garment_id":"MS-083","garment_name":"Blue Jacket, Dark Foundation"},"/collections/designs/ms-096/":{"id":"collections/designs/ms-096","label":"Soft Ivory Tailoring \u2014 Design","section":"collections","garment_id":"MS-096","garment_name":"Soft Ivory Tailoring"},"/collections/designs/ms-117/":{"id":"collections/designs/ms-117","label":"Light Grey & Navy Contrast \u2014 Design","section":"collections","garment_id":"MS-117","garment_name":"Light Grey & Navy Contrast"},"/collections/designs/ms-139/":{"id":"collections/designs/ms-139","label":"Ivory Elegance One-Button Suit \u2014 Design","section":"collections","garment_id":"MS-139","garment_name":"Ivory Elegance One-Button Suit"},"/collections/designs/ms-140/":{"id":"collections/designs/ms-140","label":"Skyline Double-Breasted Suit \u2014 Design","section":"collections","garment_id":"MS-140","garment_name":"Skyline Double-Breasted Suit"},"/collections/designs/ms-141/":{"id":"collections/designs/ms-141","label":"Royal Ivory Three-Piece Suit \u2014 Design","section":"collections","garment_id":"MS-141","garment_name":"Royal Ivory Three-Piece Suit"},"/collections/designs/ms-142/":{"id":"collections/designs/ms-142","label":"Royal Ivory Tuxedo \u2014 Design","section":"collections","garment_id":"MS-142","garment_name":"Royal Ivory Tuxedo"},"/collections/designs/ms-143/":{"id":"collections/designs/ms-143","label":"Burgundy Grace Women's Single-Breasted Suit \u2014 Design","section":"collections","garment_id":"MS-143","garment_name":"Burgundy Grace Women's Single-Breasted Suit"},"/collections/designs/ms-144/":{"id":"collections/designs/ms-144","label":"Midnight Elegance Women's Double-Breasted Suit \u2014 Design","section":"collections","garment_id":"MS-144","garment_name":"Midnight Elegance Women's Double-Breasted Suit"},"/collections/designs/ms-145/":{"id":"collections/designs/ms-145","label":"Burgundy Royale Women's Skirt Suit \u2014 Design","section":"collections","garment_id":"MS-145","garment_name":"Burgundy Royale Women's Skirt Suit"},"/collections/designs/ms-146/":{"id":"collections/designs/ms-146","label":"Camel Grace Women's Three-Piece Suit \u2014 Design","section":"collections","garment_id":"MS-146","garment_name":"Camel Grace Women's Three-Piece Suit"},"/collections/designs/rose-elegance-suit/":{"id":"collections/designs/rose-elegance-suit","label":"Rose Elegance Suit \u2014 Design","section":"collections","garment_id":"MS-150","garment_name":"Rose Elegance Suit"},"/collections/designs/royal-blue-executive-womens-three-piece/":{"id":"collections/designs/royal-blue-executive-womens-three-piece","label":"Royal Blue Executive Women's Three-Piece Pantsuit \u2013 Signature Collection \u2014 Design","section":"collections","garment_id":"MS-151","garment_name":"Royal Blue Executive Women's Three-Piece Pantsuit \u2013 Signature Collection"},"/collections/designs/sky-blue-elegance-suit/":{"id":"collections/designs/sky-blue-elegance-suit","label":"Sky Blue Elegance Suit \u2014 Design","section":"collections","garment_id":"MS-149","garment_name":"Sky Blue Elegance Suit"},"/contact/":{"id":"contact","label":"Contact Mr Sewing Fashion","section":"contact"},"/customer-information/":{"id":"customer-information","label":"Service Information & Options","section":"customer-information"},"/delivery-and-collection/":{"id":"delivery-and-collection","label":"Shipping & Delivery","section":"delivery-and-collection"},"/faq/":{"id":"faq","label":"Tailoring FAQs for Kigali Clients","section":"faq"},"/guides/fabrics/":{"id":"guides/fabrics","label":"Fabric Guide","section":"guides"},"/guides/fabrics/americano/":{"id":"guides/fabrics/americano","label":"Americano Collection","section":"guides"},"/guides/fabrics/cotton/":{"id":"guides/fabrics/cotton","label":"Cotton Collection","section":"guides"},"/guides/fabrics/linen/":{"id":"guides/fabrics/linen","label":"Linen Collection","section":"guides"},"/guides/fabrics/polyester/":{"id":"guides/fabrics/polyester","label":"Polyester Collection","section":"guides"},"/guides/fabrics/star/":{"id":"guides/fabrics/star","label":"Star Collection","section":"guides"},"/guides/fabrics/super/":{"id":"guides/fabrics/super","label":"Super Collection","section":"guides"},"/guides/fabrics/wool/":{"id":"guides/fabrics/wool","label":"Wool Collection","section":"guides"},"/loyalty-program/":{"id":"loyalty-program","label":"Loyalty Program","section":"loyalty-program"},"/mensuits/":{"id":"mensuits","label":"Men\u2019s Suits in Kigali","section":"mensuits"},"/mensuits/double-breasted/":{"id":"mensuits/double-breasted","label":"Men's Double-Breasted Suits","section":"mensuits"},"/mensuits/kaunda/":{"id":"mensuits/kaunda","label":"Men's Kaunda Suits","section":"mensuits"},"/mensuits/single-breasted/":{"id":"mensuits/single-breasted","label":"Men's Single-Breasted Suits","section":"mensuits"},"/mensuits/three-piece/":{"id":"mensuits/three-piece","label":"Men's Three-Piece Suits","section":"mensuits"},"/mensuits/tuxedos-formalwear/":{"id":"mensuits/tuxedos-formalwear","label":"Men's Tuxedos & Formalwear","section":"mensuits"},"/our-work/":{"id":"our-work","label":"Tailoring Portfolio in Kigali","section":"our-work"},"/our-work/blue-jacket-black-trousers/":{"id":"our-work/blue-jacket-black-trousers","label":"Blue Jacket, Dark Foundation","section":"our-work"},"/our-work/cobalt-blue-suit/":{"id":"our-work/cobalt-blue-suit","label":"Cobalt Blue Suit","section":"our-work"},"/our-work/light-grey-and-navy/":{"id":"our-work/light-grey-and-navy","label":"Light Grey & Navy Contrast","section":"our-work"},"/our-work/off-white-graduation-suit/":{"id":"our-work/off-white-graduation-suit","label":"Off-White Graduation Suit","section":"our-work"},"/our-work/soft-ivory-tailoring/":{"id":"our-work/soft-ivory-tailoring","label":"Soft Ivory Tailoring","section":"our-work"},"/services/alterations/":{"id":"services/alterations","label":"Clothing Alterations & Repairs in Kigali","section":"services","service":"alterations"},"/services/custom-tailoring/":{"id":"services/custom-tailoring","label":"Custom Tailoring & Clothing in Kigali, Rwanda","section":"services","service":"custom-tailoring"},"/services/garment-care/":{"id":"services/garment-care","label":"Garment Care & Cleaning in Kigali","section":"services","service":"garment-care"},"/services/mobile-fitting/":{"id":"services/mobile-fitting","label":"On-site Tailoring Appointments in Kigali","section":"services","service":"mobile-fitting"},"/services/vip/":{"id":"services/vip","label":"VIP Styling & Garment Assistance in Kigali","section":"services","service":"vip"},"/suits/":{"id":"suits","label":"Suits in Kigali, Rwanda","section":"suits"},"/womensuits/":{"id":"womensuits","label":"Women's Suits in Kigali","section":"womensuits"},"/womensuits/double-breasted/":{"id":"womensuits/double-breasted","label":"Women's Double-Breasted Suits","section":"womensuits"},"/womensuits/single-breasted/":{"id":"womensuits/single-breasted","label":"Women's Single-Breasted Suits","section":"womensuits"},"/womensuits/skirt-suits/":{"id":"womensuits/skirt-suits","label":"Women's Skirt Suits","section":"womensuits"},"/womensuits/three-piece/":{"id":"womensuits/three-piece","label":"Women's Three-Piece Suits","section":"womensuits"},"/payments/":{"id":"payments","label":"Payments & Express Service","section":"payments"},"/benefits/":{"id":"benefits","label":"Offers, Discounts & Suit Benefits","section":"benefits"},"/collections/designs/elegant-white-power-suit/":{"id":"collections/designs/elegant-white-power-suit","label":"Elegant White Power Suit \u2014 Design Reference","section":"collections","garment_id":"MS-174","garment_name":"Elegant White Power Suit"},"/collections/designs/classic-brown-executive-suit/":{"id":"collections/designs/classic-brown-executive-suit","label":"Classic Brown Executive Suit \u2014 Design Reference","section":"collections","garment_id":"MS-175","garment_name":"Classic Brown Executive Suit"},"/collections/designs/lavender-elegance-suit/":{"id":"collections/designs/lavender-elegance-suit","label":"Lavender Elegance Suit \u2014 Design Reference","section":"collections","garment_id":"MS-176","garment_name":"Lavender Elegance Suit"},"/clothing/mens-trousers/":{"id":"mens-trousers","label":"Men\u2019s Trousers in Kigali","section":"clothing","service":"custom-tailoring"},"/clothing/womens-trousers/":{"id":"womens-trousers","label":"Women\u2019s Trousers in Kigali","section":"clothing","service":"custom-tailoring"},"/clothing/mens-shirts/":{"id":"mens-shirts","label":"Men\u2019s Shirts in Kigali","section":"clothing","service":"custom-tailoring"},"/clothing/womens-shirts-blouses/":{"id":"womens-shirts-blouses","label":"Women\u2019s Shirts & Blouses in Kigali","section":"clothing","service":"custom-tailoring"},"/clothing/complete-outfits/":{"id":"complete-outfits","label":"Coordinated Custom Outfits in Kigali","section":"clothing","service":"custom-tailoring"},"/clothing/jackets-separates/":{"id":"jackets-separates","label":"Custom Jackets & Separates in Kigali","section":"clothing","service":"custom-tailoring"},"/uniforms-group-orders/":{"id":"uniforms-group-orders","label":"Uniforms & Group Tailoring Enquiries","section":"uniforms-group-orders"},"/collections/designs/legacy-navy-graduation-suit/":{"id":"collections/designs/legacy-navy-graduation-suit","label":"Legacy Navy Graduation Suit","section":"collections","garment_id":"MS-177","garment_name":"Legacy Navy Graduation Suit"},"/our-work/legacy-navy-graduation-suit/":{"id":"our-work/legacy-navy-graduation-suit","label":"Legacy Navy Graduation Suit","section":"our-work"},"/services/curtains/":{"id":"services/curtains","label":"Custom Curtains & Installation in Kigali","section":"services"},"/faq/custom-tailoring/":{"id":"faq/custom-tailoring","label":"Custom Tailoring","section":"faq","faq_topic":"custom-tailoring"},"/faq/wedding-tailoring/":{"id":"faq/wedding-tailoring","label":"Wedding & Civil Wedding Tailoring","section":"faq","faq_topic":"wedding-tailoring"},"/faq/graduation-tailoring/":{"id":"faq/graduation-tailoring","label":"Graduation Tailoring","section":"faq","faq_topic":"graduation-tailoring"},"/faq/mobile-fitting/":{"id":"faq/mobile-fitting","label":"On-site Service","section":"faq","faq_topic":"mobile-fitting"},"/faq/alterations/":{"id":"faq/alterations","label":"Alterations & Repairs","section":"faq","faq_topic":"alterations"},"/faq/express-tailoring/":{"id":"faq/express-tailoring","label":"Standard & Express","section":"faq","faq_topic":"express-tailoring"},"/faq/garment-care/":{"id":"faq/garment-care","label":"Garment Care","section":"faq","faq_topic":"garment-care"},"/faq/collections-designs/":{"id":"faq/collections-designs","label":"Suits & Design References","section":"faq","faq_topic":"collections-designs"},"/faq/measurements-fittings/":{"id":"faq/measurements-fittings","label":"Measurements & Fittings","section":"faq","faq_topic":"measurements-fittings"},"/faq/prices-packages-payments/":{"id":"faq/prices-packages-payments","label":"Pricing, Advances & Payment Arrangements","section":"faq","faq_topic":"prices-packages-payments"},"/faq/booking-visiting/":{"id":"faq/booking-visiting","label":"Booking, Locations & Visiting","section":"faq","faq_topic":"booking-visiting"},"/faq/production-delivery/":{"id":"faq/production-delivery","label":"Completion, Shipping & Delivery","section":"faq","faq_topic":"production-delivery"},"/faq/cancellations-changes/":{"id":"faq/cancellations-changes","label":"Cancellations, Refunds & Order Changes","section":"faq","faq_topic":"cancellations-changes"},"/faq/privacy-photographs/":{"id":"faq/privacy-photographs","label":"Privacy Policy & Customer Photographs","section":"faq","faq_topic":"privacy-photographs"},"/faq/shirts-trousers-outfits/":{"id":"faq/shirts-trousers-outfits","label":"Shirts, Trousers & Outfits","section":"faq","faq_topic":"shirts-trousers-outfits"},"/faq/fabrics-elegra/":{"id":"faq/fabrics-elegra","label":"Fabrics & Elegra Fabrics","section":"faq","faq_topic":"fabrics-elegra"},"/faq/patterned-special-fabrics/":{"id":"faq/patterned-special-fabrics","label":"Patterned & Special Fabrics","section":"faq","faq_topic":"patterned-special-fabrics"},"/faq/offers-discounts-benefits/":{"id":"faq/offers-discounts-benefits","label":"Offers, Discounts & Benefits","section":"faq","faq_topic":"offers-discounts-benefits"},"/faq/loyalty-programme/":{"id":"faq/loyalty-programme","label":"Loyalty Programme","section":"faq","faq_topic":"loyalty-programme"},"/faq/referral-programme/":{"id":"faq/referral-programme","label":"Referral Programme","section":"faq","faq_topic":"referral-programme"},"/faq/terms-document-access/":{"id":"faq/terms-document-access","label":"Terms & Conditions Document Access","section":"faq","faq_topic":"terms-document-access"},"/enquiry-received/":{"id":"enquiry-received","label":"Request Status","section":"enquiry-status"}},"services":{"custom-tailoring":"Custom Tailoring","alterations":"Clothing Alterations & Repairs","garment-care":"Garment Care & Cleaning","mobile-fitting":"On-site Service","vip":"VIP Services"},"designs":{"MS-177":{"name":"Legacy Navy Graduation Suit","route":"/collections/designs/legacy-navy-graduation-suit/","photoCount":8,"canonicalId":"MS-177","photoIndexes":[0,1,2,3,4,5,6,7]},"MS-174":{"name":"Elegant White Power Suit","route":"/collections/designs/elegant-white-power-suit/","photoCount":1,"canonicalId":"MS-174","photoIndexes":[0]},"MS-175":{"name":"Classic Brown Executive Suit","route":"/collections/designs/classic-brown-executive-suit/","photoCount":1,"canonicalId":"MS-175","photoIndexes":[0]},"MS-176":{"name":"Lavender Elegance Suit","route":"/collections/designs/lavender-elegance-suit/","photoCount":1,"canonicalId":"MS-176","photoIndexes":[0]},"MS-096":{"name":"Soft Ivory Tailoring","route":"/collections/designs/ms-096/","photoCount":1,"canonicalId":"MS-096","photoIndexes":[0]},"MS-117":{"name":"Light Grey & Navy Contrast","route":"/collections/designs/ms-117/","photoCount":1,"canonicalId":"MS-117","photoIndexes":[0]},"MS-005":{"name":"Off-White Graduation Suit","route":"/collections/designs/ms-005/","photoCount":3,"canonicalId":"MS-005","photoIndexes":[0,1,2]},"MS-006":{"name":"Off-White Graduation Suit","route":"/collections/designs/ms-006/","photoCount":1,"canonicalId":"MS-005","photoIndexes":[1]},"MS-007":{"name":"Off-White Graduation Suit","route":"/collections/designs/ms-007/","photoCount":1,"canonicalId":"MS-005","photoIndexes":[2]},"MS-029":{"name":"Kaunda Jacket Style Selection","route":"/collections/designs/ms-029/","photoCount":1,"canonicalId":"MS-029","photoIndexes":[0]},"MS-030":{"name":"Black Short-Sleeved Kaunda Suit","route":"/collections/designs/ms-030/","photoCount":1,"canonicalId":"MS-030","photoIndexes":[0]},"MS-031":{"name":"Black Stand-Collar Kaunda Suit","route":"/collections/designs/ms-031/","photoCount":1,"canonicalId":"MS-031","photoIndexes":[0]},"MS-032":{"name":"Burgundy Stand-Collar Kaunda Jacket","route":"/collections/designs/ms-032/","photoCount":1,"canonicalId":"MS-032","photoIndexes":[0]},"MS-033":{"name":"Teal Stand-Collar Kaunda Jacket","route":"/collections/designs/ms-033/","photoCount":1,"canonicalId":"MS-033","photoIndexes":[0]},"MS-034":{"name":"Light Blue Four-Pocket Kaunda Jacket","route":"/collections/designs/ms-034/","photoCount":1,"canonicalId":"MS-034","photoIndexes":[0]},"MS-035":{"name":"Navy Stand-Collar Kaunda Jacket","route":"/collections/designs/ms-035/","photoCount":1,"canonicalId":"MS-035","photoIndexes":[0]},"MS-036":{"name":"Cream Four-Pocket Kaunda Jacket","route":"/collections/designs/ms-036/","photoCount":1,"canonicalId":"MS-036","photoIndexes":[0]},"MS-069":{"name":"Cobalt Blue Suit","route":"/collections/designs/ms-069/","photoCount":1,"canonicalId":"MS-069","photoIndexes":[0]},"MS-083":{"name":"Blue Jacket, Dark Foundation","route":"/collections/designs/ms-083/","photoCount":1,"canonicalId":"MS-083","photoIndexes":[0]},"MS-139":{"name":"Ivory Elegance One-Button Suit","route":"/collections/designs/ms-139/","photoCount":1,"canonicalId":"MS-139","photoIndexes":[0]},"MS-140":{"name":"Skyline Double-Breasted Suit","route":"/collections/designs/ms-140/","photoCount":1,"canonicalId":"MS-140","photoIndexes":[0]},"MS-141":{"name":"Royal Ivory Three-Piece Suit","route":"/collections/designs/ms-141/","photoCount":1,"canonicalId":"MS-141","photoIndexes":[0]},"MS-142":{"name":"Royal Ivory Tuxedo","route":"/collections/designs/ms-142/","photoCount":1,"canonicalId":"MS-142","photoIndexes":[0]},"MS-143":{"name":"Burgundy Grace Women's Single-Breasted Suit","route":"/collections/designs/ms-143/","photoCount":1,"canonicalId":"MS-143","photoIndexes":[0]},"MS-144":{"name":"Midnight Elegance Women's Double-Breasted Suit","route":"/collections/designs/ms-144/","photoCount":1,"canonicalId":"MS-144","photoIndexes":[0]},"MS-145":{"name":"Burgundy Royale Women's Skirt Suit","route":"/collections/designs/ms-145/","photoCount":1,"canonicalId":"MS-145","photoIndexes":[0]},"MS-146":{"name":"Camel Grace Women's Three-Piece Suit","route":"/collections/designs/ms-146/","photoCount":1,"canonicalId":"MS-146","photoIndexes":[0]},"MS-147":{"name":"Midnight Black Double-Breasted Suit \u2013 Gold Edition","route":"/collections/designs/midnight-black-double-breasted-gold/","photoCount":1,"canonicalId":"MS-147","photoIndexes":[0]},"MS-148":{"name":"Ivory Elegance Shawl-Lapel Tuxedo \u2013 Black Tie Edition","route":"/collections/designs/ivory-elegance-shawl-tuxedo-black-tie/","photoCount":1,"canonicalId":"MS-148","photoIndexes":[0]},"MS-149":{"name":"Sky Blue Elegance Suit","route":"/collections/designs/sky-blue-elegance-suit/","photoCount":1,"canonicalId":"MS-149","photoIndexes":[0]},"MS-150":{"name":"Rose Elegance Suit","route":"/collections/designs/rose-elegance-suit/","photoCount":1,"canonicalId":"MS-150","photoIndexes":[0]},"MS-151":{"name":"Royal Blue Executive Women's Three-Piece Pantsuit \u2013 Signature Collection","route":"/collections/designs/royal-blue-executive-womens-three-piece/","photoCount":1,"canonicalId":"MS-151","photoIndexes":[0]}},"navigation":{"queries":{"/collections/":{"style":["","double-breasted","kaunda","single-breasted"],"occasion":["","ceremonial","civil-wedding","graduation","wedding"]}},"anchors":{"/faq/custom-tailoring/":["start-order","garment-options","own-fabric","design-details","tailoring-preparation","tailoring-next","double-breasted-cost","children-tailoring","parent-child-offer","mens-suit-cost","womens-suit-cost"],"/faq/wedding-tailoring/":["wedding-options","wedding-enquiry","wedding-fittings","wedding-inspiration","wedding-quote"],"/faq/graduation-tailoring/":["graduation-options","graduation-reference","graduation-fitting","graduation-gallery","graduation-inclusions"],"/faq/mobile-fitting/":["mobile-how","mobile-location","mobile-prepare","mobile-fees","mobile-confirm","workplace-measurement","vip-price","mobile-visit-cost","event-assistance-cost","vip-cost","onsite-package","onsite-payment"],"/faq/alterations/":["alter-existing","alter-options","alter-quote","alter-timing","alter-payment","alter-concern","alter-four-days","alterations-cost"],"/faq/express-tailoring/":["express-request","express-details","express-delivery","express-availability","express-charge","after-hours","overnight","express-cost","after-hours-cost","urgent-deadline-assessment","express-advance"],"/faq/garment-care/":["care-enquiry","care-preparation","care-included","care-payment","care-timing","care-handover","washing-suit-cost"],"/faq/collections-designs/":["collections-purpose","collections-browse","collections-share","collections-occasion","collections-customise"],"/faq/measurements-fittings/":["measure-prepare","measure-options","measure-send","measure-ease","measure-concern","measurement-appointments","independent-consultation-cost","order-measurement-visit","online-measurements"],"/faq/prices-packages-payments/":["cotton-prices","suit-contents","suit-package","suit-balance","standalone-payment","higher-collections","shirt-skirt","payment-methods","domestic-deposit","international-payment","suit-starting-cost","tuxedo-cost","standard-service-cost","children-cost","shop-product-cost","suit-tier-differences","suit-complimentary-cleanings","suit-cleaning-window","suit-followup-shirt","suit-benefit-transport","fabric-tier-pricing","bulk-order-discount","payment-verification","flexible-advance","exceptional-payment-deadline","payment-documents","full-payment-release"],"/faq/booking-visiting/":["locations","appointment-needed","request-appointment","reschedule","directions"],"/faq/production-delivery/":["production-start","tailoring-timing","delivery-arrangements","ready-notice","late-collection","outside-kigali","international-shipping","kigali-round-trip","deadline-not-accepted","standard-tailoring","customer-delays","quotation-response-times","kigali-delivery","customer-collection","submission-confirmation"],"/faq/cancellations-changes/":["cancel-before","cancel-after","refund-review","order-change","policy-documents","overdue-advance","overdue-cancellation","restart-cancelled-order"],"/faq/privacy-photographs/":["photo-permission","form-processing","photo-request","data-questions","privacy-payments"],"/faq/shirts-trousers-outfits/":["separates-enquiry","separates-fabric-options","outfits-reference-work"],"/faq/fabrics-elegra/":["elegra-meaning","fabric-fibre-weave","elegra-prices-stock"],"/faq/patterned-special-fabrics/":["patterned-special-meaning","patterned-special-confirmation","patterned-special-own-fabric"],"/faq/offers-discounts-benefits/":["benefits-included","benefits-cleaning-gifts","benefits-family-group","benefits-combination"],"/faq/loyalty-programme/":["loyalty-begin","loyalty-first-multiple","loyalty-combine"],"/faq/referral-programme/":["referral-customer-benefit","referral-commission-benefit","referral-participation","referral-discount-combination"],"/faq/terms-document-access/":["terms-open-current","terms-reading-agreement","terms-keep-progress"]}}}};
 if(!config)return;
 const official=()=>['mrsewingfashion.com','www.mrsewingfashion.com'].includes(location.hostname.toLowerCase());
 const topLevel=window.top===window;
 const consentKey='mrsewing:measurement-consent:v2',attrKey='mrsewing:measurement-attribution:v1',pendingKey='mrsewing:measurement-pending:v1';
 const receiptKey='mrsewing:measurement-receipt:v1',deliveredKey='mrsewing:measurement-delivered:v1',receiptRoute='/enquiry-received/';
 const allowedServices=new Set(['custom-tailoring','alterations','garment-care','mobile-fitting','vip','shop','curtains']);
 const known=new Set(['page_view','service_view','design_view','photo_open','fabric_information_open','service_information_open','design_selection','fabric_selection','request_started','request_step_completed','request_submission_failed','email_contact_click',...config.conversions.filter(c=>c.enabled).map(c=>c.event)]);
 const metaOnlyEvents=new Set(['photo_open','fabric_information_open','service_information_open']);
 const publicActions={request_started:['configuration_open','appointment_configuration'],design_selection:['quotation_addition'],request_step_completed:['quotation_addition','quotation_review']};
 const publicAction=value=>Object.hasOwn(publicActions,value.eventName)&&publicActions[value.eventName].includes(value.publicAction)?value.publicAction:null;
 const ttl=config.attribution.ttlMs,pendingTtl=config.attribution.pendingEventTtlMs;
 let initialURL=location.href;try{initialURL=performance.getEntriesByType('navigation')[0]?.name||initialURL;}catch{}
 function initialContextSafe(vendor){try{const u=new URL(initialURL);for(const[k,v]of [...u.searchParams]){if(k.startsWith('utm_')){if(!config.attribution.keys.includes(k)||!campaignValue(k,v))return false;u.searchParams.delete(k);}}return safeURL(u.href,vendor);}catch{return false;}}
 const received=new Set(),sentGoogle=new Set(),sentMeta=new Set(),pageIds={};
 let localStore,sessionStore;try{localStore=window.localStorage;}catch{}try{sessionStore=window.sessionStorage;}catch{}
 let currentChoice=null,choiceSignature,consentEpoch=0,syncingConsent=false,localDenied=false,attributionRevoked=false,gtmStarted=false,googleLoaded=false,googleReady=false,banner=null,firstPageId=null,handoffScheduled=false;
 const uid=()=>{try{return crypto.randomUUID();}catch{return null;}};
 const store=(storage,key,value)=>{try{storage.setItem(key,JSON.stringify(value));return true;}catch{return false;}};
 const read=(storage,key)=>{try{return JSON.parse(storage.getItem(key)||'null');}catch{return null;}};
 const remove=(storage,key)=>{try{storage.removeItem(key);}catch{}};
 function validChoice(c){
  if(!c||c.version!==2||!['accepted','declined'].includes(c.choice)||(c.scope!==undefined&&typeof c.scope!=='string'))return null;
  if(c.revision!==undefined&&(typeof c.revision!=='string'||!/^[A-Za-z0-9-]{1,80}$/.test(c.revision)))return null;
  return c;
 }
 function sameConsent(value){return(value?.consentRevision??null)===(currentChoice?.revision??null);}
 function clearMeasurementStores(){remove(sessionStore,attrKey);remove(sessionStore,pendingKey);remove(sessionStore,receiptKey);remove(sessionStore,deliveredKey);handoffScheduled=false;}
 function notifyConsent(granted){
  if(!granted){
   // Before GTM consumes its queue, discard optional events accepted earlier.
   // Keep bootstrap/configuration and consent commands; keep sent IDs as well.
   if(!googleLoaded&&Array.isArray(window.dataLayer)){
    for(let n=window.dataLayer.length-1;n>=0;n--){
     const row=window.dataLayer[n];
     if(row?.event==='mr_measurement_ready'||(known.has(row?.event)&&row.mr_measurement_allowed===true&&row.mr_consent_google===true))window.dataLayer.splice(n,1);
    }
    googleReady=false;
   }
   window.dataLayer=window.dataLayer||[];window.dataLayer.push({mr_measurement_allowed:false,mr_consent_google:false});
  }
  consentCommand(granted);
  window.dispatchEvent(new CustomEvent('mrsewing:tracking-consent',{detail:{granted}}));
 }
 function syncConsent(){
  // Persistence is authoritative, including removal, malformed data and loss of
  // storage access. A cached acceptance must never outlive a shared withdrawal.
  const choice=localDenied?null:validChoice(read(localStore,consentKey));
  const signature=choice?JSON.stringify([choice.choice,choice.scope||null,choice.revision||null]):'none';
  if(syncingConsent||signature===choiceSignature)return choice;
  const previous=currentChoice,initialized=choiceSignature!==undefined;
  currentChoice=choice;choiceSignature=signature;consentEpoch++;syncingConsent=true;
  try{
   // A replaced acceptance may hide withdrawal/reacceptance while a page was
   // suspended. Keep sent IDs, but never recover that page's old pending data.
   if(initialized||choice?.choice!=='accepted'){
    if(previous?.choice==='accepted')attributionRevoked=true;
    clearMeasurementStores();if(initialized&&(previous?.choice==='accepted'||choice?.choice!=='accepted'))notifyConsent(false);
   }
   if(choice?.choice==='accepted'){
    notifyConsent(true);captureAttribution();startGoogle();pageEvents();flush();
   }
  }finally{syncingConsent=false;}
  return syncConsent(); // Reconcile a change made during a synchronous callback.
 }
 function consentGranted(){return syncConsent()?.choice==='accepted';}
 function expandedConsentGranted(){const c=syncConsent();return c?.choice==='accepted'&&c.scope==='public-activity-v2';}
 const metaPublicRoutes=new Set([...config.publicReferrerPaths,...Object.values(config.reporting?.designs||{}).map(row=>row.route),...["/faq/prices-packages-payments/","/faq/express-tailoring/","/faq/booking-visiting/","/faq/custom-tailoring/","/faq/wedding-tailoring/","/faq/graduation-tailoring/","/faq/mobile-fitting/","/faq/alterations/","/faq/garment-care/","/faq/collections-designs/","/faq/measurements-fittings/","/faq/production-delivery/","/faq/cancellations-changes/","/faq/privacy-photographs/"]]);
 function publicPageKey(){return metaPublicRoutes.has(location.pathname)&&!privateDocument()?location.pathname:null;}
 function campaignValue(key,value){
  if(typeof value!=='string'||!value)return false;
  if(/clid$|^gbraid$|^wbraid$/.test(key))return /^[A-Za-z0-9_-]{5,256}$/.test(value);
  return /^[A-Za-z0-9_. -]{1,80}$/.test(value)&&!/\d{7,}|@|https?:|[<>]/i.test(value);
 }
 function privateDocument(){
  const route=location.pathname.toLowerCase().replace(/\.html$/,'/');
  if(/^\/(?:request|booking(?:-[a-z-]+)?|privacy-policy|terms-and-conditions|refund-policy|customer-support|measurement-submission|referral-program|staff|whatsapp|shop)(?:\/|$)/.test(route)||
     /\/(?:selected-designs|fabric|measurements)(?:\/|$)/.test(route)||
     /^\/services\/(?:custom-tailoring\/(?:special-order|standard-order|design-choice)|vip\/subscription)(?:\/|$)/.test(route))return true;
  try{return !!document.querySelector('#customerRequestForm,#submissionForm,#bookingForm,form[data-commerce-form],form[data-shop-whatsapp-form],form[data-request-form],form[data-quotation-form],[data-quotation-private]');}catch{return true;}
 }
 // Only a bounded, non-personal Tag Assistant marker is eligible for Google debugging.
 function googleDebugMarker(k,v,vendor){return vendor==='google'&&k==='gtm_debug'&&(v==='x'||/^\d{13}$/.test(v));}
 function approvedPublicQuery(u,key,value,vendor){
  return vendor==='meta'&&expandedConsentGranted()&&u.origin===location.origin&&u.searchParams.getAll(key).length===1&&
   Array.isArray(config.reporting?.navigation?.queries?.[u.pathname]?.[key])&&config.reporting.navigation.queries[u.pathname][key].includes(value);
 }
 function approvedPublicAnchor(u,vendor){
  try{return vendor==='meta'&&expandedConsentGranted()&&u.origin===location.origin&&
   Array.isArray(config.reporting?.navigation?.anchors?.[u.pathname])&&config.reporting.navigation.anchors[u.pathname].includes(decodeURIComponent(u.hash.slice(1)));}catch{return false;}
 }
 function safeURL(raw,vendor){
  try{
   const u=new URL(raw,location.href);if(u.hash&&!approvedPublicAnchor(u,vendor))return false;
   const keys=vendor==='google'?new Set(['gclid','gbraid','wbraid']):new Set(['fbclid']);
   for(const[k,v]of u.searchParams){if(k==='gender'&&['men','women','all'].includes(v))continue;if(approvedPublicQuery(u,k,v,vendor))continue;if(googleDebugMarker(k,v,vendor)&&u.searchParams.getAll(k).length===1)continue;if(!keys.has(k)||!campaignValue(k,v))return false;}
   return true;
  }catch{return false;}
 }
 function canTrack(vendor){
  if(!topLevel||!official()||!consentGranted()||privateDocument()||!initialContextSafe(vendor)||!safeURL(location.href,vendor))return false;
  if(location.pathname===receiptRoute&&!receiptState())return false;
  // SDKs can read referrers independently; never rely only on custom URL fields.
  if(document.referrer){
   try{const r=new URL(document.referrer);if(r.hash&&!approvedPublicAnchor(r,vendor))return false;
    if(r.origin===location.origin){if(!(vendor==='meta'&&expandedConsentGranted()?metaPublicRoutes.has(r.pathname):config.publicReferrerPaths.includes(r.pathname)))return false;for(const[k,v]of r.searchParams)if((k!=='gender'||!['men','women','all'].includes(v))&&!approvedPublicQuery(r,k,v,vendor)&&!(googleDebugMarker(k,v,vendor)&&r.searchParams.getAll(k).length===1))return false;}
    else if(r.pathname!=='/'||r.search)return false;
   }catch{return false;}
  }
  return true;
 }
 function captureAttribution(){
  if(!topLevel||!official()||!consentGranted()||attributionRevoked)return;
  const previous=read(sessionStore,attrKey);
  if(previous&&!sameConsent(previous)){remove(sessionStore,attrKey);attributionRevoked=true;return;}
  const retained=previous&&sameConsent(previous)&&previous.time<=Date.now()&&Date.now()-previous.time<ttl;
  let values=retained?previous.values:{};
  if(!values||typeof values!=='object')values={};
  values=Object.fromEntries(Object.entries(values).filter(([k,v])=>config.attribution.keys.includes(k)&&campaignValue(k,v)));
  const url=new URL(location.href);let changed=false;
  for(const key of config.attribution.keys){
   const value=url.searchParams.get(key);if(value&&campaignValue(key,value))values[key]=value;
   // Campaign labels can contain customer-supplied words; keep them off SDK URLs.
   if(key.startsWith('utm_')&&url.searchParams.has(key)&&!privateDocument()){url.searchParams.delete(key);changed=true;}
  }
  if(Object.keys(values).length)store(sessionStore,attrKey,{time:retained?previous.time:Date.now(),values,consentRevision:currentChoice?.revision??null});
  else remove(sessionStore,attrKey);
  if(changed)try{history.replaceState(history.state,'',url.pathname+url.search+url.hash);}catch{}
 }
 function command(){window.dataLayer=window.dataLayer||[];window.dataLayer.push(arguments);}
 function consentCommand(granted){granted=granted&&official();command('consent','update',{ad_storage:granted?'granted':'denied',ad_user_data:granted?'granted':'denied',ad_personalization:'denied',analytics_storage:'denied'});}
 function startGoogle(){
  if(!canTrack('google')||!config.gtm.productionEnabled)return;
  window.dataLayer=window.dataLayer||[];
  if(!gtmStarted){
   gtmStarted=true;window.dataLayer.push({'gtm.start':Date.now(),event:'gtm.js'});
   const script=document.createElement('script');script.async=true;script.src='https://www.googletagmanager.com/gtm.js?id='+encodeURIComponent(config.gtm.containerId);
   script.onload=()=>{googleLoaded=true;};script.referrerPolicy='no-referrer';document.head.appendChild(script);
  }
  if(!googleReady&&canTrack('google')){googleReady=true;window.dataLayer.push({event:'mr_measurement_ready',mr_measurement_allowed:true,mr_consent_google:true});}
 }
 function minimal(raw){
  if(!raw||!known.has(raw.eventName)||typeof raw.eventId!=='string'||!/^[A-Za-z0-9-]{5,80}$/.test(raw.eventId))return null;
  const value={eventName:raw.eventName,eventId:raw.eventId};
  if(allowedServices.has(raw.service))value.service=raw.service;
  if(['quotation','consultation','product'].includes(raw.kind))value.kind=raw.kind;
  if(['choose','advice','own'].includes(raw.fabricPreference))value.fabricPreference=raw.fabricPreference;
  if(Number.isInteger(raw.step)&&raw.step>=1&&raw.step<=6)value.step=raw.step;
  if(publicAction(raw))value.publicAction=raw.publicAction;
  // Viewer hooks carry only a published ID and bounded photograph ordinal.
  // Customer configuration, labels and photo URLs never cross this boundary.
  if(['design_view','photo_open'].includes(raw.eventName)&&publicDesign(raw.publicDesignId)){
   value.publicDesignId=raw.publicDesignId;
   if(Number.isInteger(raw.publicPhotoIndex)&&raw.publicPhotoIndex>=0&&raw.publicPhotoIndex<publicDesign(raw.publicDesignId).photoCount)value.publicPhotoIndex=raw.publicPhotoIndex;
  }
  if(raw.eventName==='photo_open'&&(!value.publicDesignId||value.publicPhotoIndex===undefined))return null;
  return value;
 }
 function publicDesign(id){return typeof id==='string'&&Object.hasOwn(config.reporting?.designs||{},id)?config.reporting.designs[id]:null;}
 function publicDesignContext(id,index){
  if(!expandedConsentGranted()||!canTrack('meta'))return null;
  if(id===undefined)id=Object.keys(config.reporting?.designs||{}).find(key=>config.reporting.designs[key].route===location.pathname);
  const design=publicDesign(id);if(!design)return null;
  if(index!==undefined&&(!Number.isInteger(index)||index<0||index>=design.photoCount))return null;
  const canonical=design.canonicalId||id,photo=index===undefined?undefined:(design.photoIndexes?.[index]??index);
  return{content_ids:[canonical],garment_id:canonical,garment_name:design.name,...(photo!==undefined?{photo_index:photo+1}:{})};
 }
 const successEvents=new Set(['quote_request_success','lead_form_success']);
 function deliveryRows(){
  const rows=read(sessionStore,deliveredKey);
  return Array.isArray(rows)?rows.filter(row=>row&&sameConsent(row)&&row.time<=Date.now()&&Date.now()-row.time<pendingTtl&&successEvents.has(row.eventName)&&typeof row.eventId==='string').slice(-40):[];
 }
 function restoreDelivery(value){
  if(!successEvents.has(value.eventName))return;
  const row=deliveryRows().find(row=>row.eventName===value.eventName&&row.eventId===value.eventId),key=value.eventName+':'+value.eventId;
  if(row?.google)sentGoogle.add(key);if(row?.meta)sentMeta.add(key);
 }
 function rememberDelivery(value,vendor){
  if(!successEvents.has(value.eventName)||!consentGranted())return;
  const rows=deliveryRows(),old=rows.find(row=>row.eventName===value.eventName&&row.eventId===value.eventId);
  const row=old||{eventName:value.eventName,eventId:value.eventId,time:Date.now(),consentRevision:currentChoice?.revision??null};
  row[vendor]=true;if(!old)rows.push(row);store(sessionStore,deliveredKey,rows.slice(-40));
 }
 function reportingContext(value={}){
  if(!official()||!consentGranted()||(!canTrack('google')&&!canTrack('meta')))return{};
  const settings=config.reporting||{},page=settings.pages?.[location.pathname],params={};
  if(page){
   for(const[from,to]of[['id','public_page_id'],['label','public_page_name'],['section','page_section'],['garment_id','garment_id'],['garment_name','garment_name'],['faq_topic','faq_topic']]){
    if(typeof page[from]==='string'&&page[from].length<=180)params[to]=page[from];
   }
  }
  const design=publicDesign(value.publicDesignId);
  if(design&&['design_view','photo_open'].includes(value.eventName)){
   params.garment_id=design.canonicalId||value.publicDesignId;params.garment_name=design.name;
  }
  const service=allowedServices.has(value.service)?value.service:allowedServices.has(page?.service)?page.service:null;
  if(service){params.service=service;if(typeof settings.services?.[service]==='string')params.service_name=settings.services[service];}
  if(publicAction(value))params.public_action=value.publicAction;
  const channels={whatsapp_contact_click:'whatsapp',website_call_click:'telephone',email_contact_click:'email',directions_click:'directions'};
  if(channels[value.eventName])params.contact_channel=channels[value.eventName];
  const attr=read(sessionStore,attrKey);
  if(attr&&sameConsent(attr)&&attr.time<=Date.now()&&Date.now()-attr.time<ttl){
   const source={google:'google',facebook:'facebook',fb:'facebook',instagram:'instagram',ig:'instagram',youtube:'youtube'};
   const medium={cpc:'paid_search',ppc:'paid_search',paid_search:'paid_search',paid_social:'paid_social',social:'social',organic:'organic',referral:'referral'};
   const values=attr.values||{},src=String(values.utm_source||'').toLowerCase(),med=String(values.utm_medium||'').toLowerCase();
   if(source[src])params.traffic_source=source[src];if(medium[med])params.traffic_medium=medium[med];
   // Unknown campaign words can identify people. Report only identities that
   // already exist in the approved public page/service taxonomy, never raw text.
   if(values.utm_campaign){
    const ids=new Set([...Object.values(settings.pages||{}).map(row=>row.id),...Object.keys(settings.services||{})]);
    if(ids.has(values.utm_campaign))params.campaign_public_id=values.utm_campaign;
    else params.campaign_label_status='unmapped';
   }
  }
  return params;
 }
 function deliver(value,onGoogleComplete){
  restoreDelivery(value);
  const key=value.eventName+':'+value.eventId;let sent=sentGoogle.has(key)||sentMeta.has(key);
  if(!metaOnlyEvents.has(value.eventName)&&config.gtm.productionEnabled&&config.googleAds.enabled&&canTrack('google')&&!sentGoogle.has(key)){
   startGoogle();
   // The shared choice may have changed before its storage event reaches us.
   if(canTrack('google')){sentGoogle.add(key);
   window.dataLayer.push({event:value.eventName,event_id:value.eventId,mr_measurement_allowed:true,mr_consent_google:true,
    ...(value.eventName==='whatsapp_contact_click'&&typeof onGoogleComplete==='function'?{eventCallback:onGoogleComplete,eventTimeout:500}:{}),
    ...(value.service?{service:value.service}:{}),...(value.kind?{request_kind:value.kind}:{}),
    ...(value.fabricPreference?{fabric_preference:value.fabricPreference}:{}),...(value.step?{request_step:value.step}:{}),...reportingContext(value)});
   rememberDelivery(value,'google');sent=true;}
  }
  if(canTrack('meta')&&!sentMeta.has(key)){
   sentMeta.add(key);window.dispatchEvent(new CustomEvent('mrsewing:customer-event',{detail:Object.freeze(value)}));rememberDelivery(value,'meta');sent=true;
  }
  return sent;
 }
 function flush(){
  if(!consentGranted())return;
  renderReceipt();
  const epoch=consentEpoch;
  const queue=read(sessionStore,pendingKey);remove(sessionStore,pendingKey);
  if(!Array.isArray(queue))return;
  const remaining=[];
  for(const row of queue){
   if(!consentGranted()||epoch!==consentEpoch)return;
   if(!row||!sameConsent(row)||row.time>Date.now()||Date.now()-row.time>pendingTtl)continue;
   const value=minimal(row.value);if(value){
    if(deliver(value))received.add(value.eventName+':'+value.eventId);
    else remaining.push({time:row.time,value,consentRevision:currentChoice?.revision??null});
   }
  }
  if(remaining.length&&consentGranted()&&epoch===consentEpoch)store(sessionStore,pendingKey,remaining.slice(-30));
 }
 function signal(raw,onGoogleComplete){
  const value=minimal(raw);if(!value||!consentGranted()||!official()||!topLevel)return false;
  const epoch=consentEpoch;
  const key=value.eventName+':'+value.eventId;if(received.has(key))return false;received.add(key);
  if(!deliver(value,onGoogleComplete)&&consentGranted()&&epoch===consentEpoch&&['quote_request_success','lead_form_success','whatsapp_contact_click','website_call_click','directions_click'].includes(value.eventName)){
   const old=read(sessionStore,pendingKey),queue=Array.isArray(old)?old.filter(x=>x&&sameConsent(x)&&x.time<=Date.now()&&Date.now()-x.time<pendingTtl):[];
   queue.push({time:Date.now(),value,consentRevision:currentChoice?.revision??null});store(sessionStore,pendingKey,queue.slice(-30));
  }
  return true;
 }
 function relay(raw){
  try{const target=window.top.location.origin===location.origin?window.top:window;target.dispatchEvent(new target.CustomEvent('mrsewing:measurement-input',{detail:raw}));}catch{}
 }
 function interaction(eventName,event){
  if(event?.__mrContactMeasured)return;if(event)event.__mrContactMeasured=true;
  const eventId=uid();if(eventId)relay({eventName,eventId});
 }
 // One delegate for real calls, approved directions and email; WA uses its existing helper.
 document.addEventListener('click',event=>{
  const a=event.target.closest?.('a[href]');if(!a||a.getAttribute('aria-disabled')==='true')return;
  let u;try{u=new URL(a.href,location.href);}catch{return;}
  if(u.protocol==='tel:'&&u.pathname.replace(/\D/g,'')===config.contact.telephone.replace(/\D/g,''))interaction('website_call_click',event);
  else if(u.protocol==='mailto:'&&u.pathname.toLowerCase()===config.contact.email.toLowerCase())interaction('email_contact_click',event);
  else if(config.contact.directionsURLs.includes(u.href))interaction('directions_click',event);
 },true);
 window.MrCustomerTracking=Object.freeze({consentGranted,expandedConsentGranted,publicPageKey,publicDesignContext,canTrack,reportingContext,externalTracking:official(),signal});
 function localSignals(){
  document.addEventListener('mrsewing:designselected',()=>relay({eventName:'design_selection',eventId:uid()}));
  document.addEventListener('mrsewing:fabricpreference',e=>relay({eventName:'fabric_selection',eventId:uid(),fabricPreference:e.detail?.choice==='now'?'choose':e.detail?.choice}));
  if(document.getElementById('customerRequestForm'))relay({eventName:'request_started',eventId:uid()});
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',localSignals,{once:true});else localSignals();
 if(!topLevel)return; // Embedded enquiry documents never load vendor tags or their own banner.
 window.addEventListener('mrsewing:measurement-input',e=>signal(e.detail));
 window.addEventListener('mrsewing:whatsapp-click',e=>signal({eventName:'whatsapp_contact_click',eventId:e.detail?.eventId},e.detail?.onGoogleComplete));
 window.addEventListener('mrsewing:enquiry-accepted',e=>{
  const d=e.detail;if(d?.outcome!=='provider_accepted'||!['quotation','consultation','product'].includes(d.kind)||!allowedServices.has(d.service))return;
  const value={eventName:d.kind==='quotation'&&d.service==='custom-tailoring'?'quote_request_success':'lead_form_success',eventId:d.eventId,service:d.service,kind:d.kind};
  if(signal(value)&&!d.embedded&&!d.inline)handoffAccepted(value);
 });
 // In-page quotations retain the same consented queue and private-document
 // transport guard. Closing a sensitive panel can retry delivery, but never
 // bypass URL/referrer, consent, withdrawal, event-ID or duplicate checks.
 window.addEventListener('mrsewing:quotation-safe-view',()=>{if(!privateDocument())flush();});
 function receiptState(){
  const row=read(sessionStore,receiptKey),value=minimal(row?.value);
  return row?.accepted===true&&sameConsent(row)&&row.time<=Date.now()&&Date.now()-row.time<pendingTtl&&value&&successEvents.has(value.eventName)?{...row,value}:null;
 }
 function renderReceipt(){
  if(location.pathname!==receiptRoute||!official()||!consentGranted())return;
  const row=receiptState();if(!row)return;
  const heading=document.querySelector('[data-enquiry-receipt-heading]'),message=document.querySelector('[data-enquiry-receipt-message]'),note=document.querySelector('[data-enquiry-receipt-note]');
  if(!heading||!message)return;
  heading.textContent='Request Submitted for Review';
  if(row.value.kind==='quotation'&&row.value.service==='custom-tailoring'){
   message.textContent='Thank you. Mr Sewing Fashion will review your request and contact you through WhatsApp or by phone about your quotation.';
   if(note)note.textContent='Your order and requested completion date are not yet confirmed.';
  }else if(row.value.kind==='consultation'){
   message.textContent='The submission service accepted your consultation request for review. This does not confirm an appointment, service, order or quotation. Our team will review your preferences.';
   if(note)note.textContent='No appointment, service, order or quotation is confirmed by submitting.';
  }else{
   message.textContent='The submission service accepted your request. This is not confirmation of an order, appointment, production start, payment or refund approval. Our team will review the details.';
   if(note)note.textContent='No order, appointment, payment or refund is confirmed by submitting.';
  }
 }
 function handoffAccepted(value){
  if(handoffScheduled||!topLevel||!official()||!consentGranted()||!privateDocument()||value.service==='shop')return;
  if(!store(sessionStore,receiptKey,{accepted:true,time:Date.now(),value:minimal(value),consentRevision:currentChoice?.revision??null}))return;
  const schedule=window.setTimeout;if(typeof schedule!=='function')return;
  handoffScheduled=true;const epoch=consentEpoch;
  schedule(()=>{
   if(!consentGranted()||epoch!==consentEpoch||!receiptState())return;
   // This is an actual neutral top-level document, never a hidden vendor frame.
   // Referrer policy prevents SDKs learning the preceding private form URL.
   const link=document.createElement('a');link.href=receiptRoute;link.referrerPolicy='no-referrer';link.rel='noreferrer';link.hidden=true;
   document.body.appendChild(link);link.click();
  },0);
 }
 function pageEvents(){
  if(location.pathname===receiptRoute)return; // Status views are not new leads/page visits.
  if(!firstPageId)firstPageId=uid();if(firstPageId)signal({eventName:'page_view',eventId:firstPageId});
  const service=location.pathname.match(/^\/services\/(custom-tailoring|alterations|garment-care|mobile-fitting|vip)\/$/)?.[1];
  if(service)signal({eventName:'service_view',eventId:pageIds.service||(pageIds.service=uid()),service});
  if(/^\/collections\/designs\/[a-z0-9-]+\/$/.test(location.pathname)&&(document.querySelector('[data-select-design]')||document.querySelector('#open-photo.design-photo-link')))signal({eventName:'design_view',eventId:pageIds.design||(pageIds.design=uid())});
 }
 function close(){banner?.remove();banner=null;}
 function choose(choice){
  const persisted=store(localStore,consentKey,{version:2,choice,scope:'public-activity-v2',revision:uid()||String(Date.now())});
  // If a browser refuses persistence, optional transports fail closed while
  // essential forms, selections and contact links continue on the current page.
  localDenied=!persisted;if(choice==='declined'){clearMeasurementStores();if(!persisted)remove(localStore,consentKey);}close();syncConsent();
 }
 function openPreferences(){
  close();banner=document.createElement('section');banner.className='mr-tracking-consent';banner.setAttribute('role','region');banner.setAttribute('aria-label','Advertising cookie preferences');
  const title=document.createElement('h2');title.textContent='We use cookies';
  const p=document.createElement('p');p.textContent='Optional cookies let Google measure advertising and Meta measure public website visits, designs, photographs, FAQ interactions, scrolling, engagement and contact or enquiry actions, including visits not from ads. ';
  const link=document.createElement('a');link.href='/privacy-policy/';link.textContent='Privacy Policy';p.append(link);
  const controls=document.createElement('div');controls.className='mr-tracking-controls';
  for(const[label,value]of[['Reject','declined'],['Accept','accepted']]){
   const button=document.createElement('button');button.type='button';button.textContent=label;button.addEventListener('click',()=>choose(value));controls.append(button);
  }
  banner.append(title,p,controls);document.body.append(banner);
 }
 function ready(){
  const preview=location.hostname.endsWith('.pages.dev')&&new URLSearchParams(location.search).get('tracking_preview')==='1';
  const stage=location.hostname==='mrsewing-staging.pages.dev'||location.hostname.endsWith('.mrsewing-staging.pages.dev');
  if(official()||preview||stage){
   const manage=document.createElement('button');manage.type='button';manage.className='mr-cookie-manage';manage.textContent='Cookie preferences';manage.addEventListener('click',openPreferences);
   (document.querySelector('#site-footer,footer,.homepage-footer')||document.body).append(manage);
   if((!validChoice(read(localStore,consentKey))||(consentGranted()&&!expandedConsentGranted()))&&!privateDocument()&&(official()||preview))openPreferences();
  }
  syncConsent();
 }
 window.addEventListener('storage',event=>{
  if((event.storageArea&&event.storageArea!==localStore)||(event.key!==null&&event.key!==consentKey))return;
  localDenied=false;
  // Read the latest shared value, but do not miss an intervening withdrawal
  // when several storage notifications were queued while this page was frozen.
  let changed;try{changed=validChoice(JSON.parse(event.newValue||'null'));}catch{}
  if(changed?.choice!=='accepted'){
   if(currentChoice?.choice==='accepted')attributionRevoked=true;
   clearMeasurementStores();notifyConsent(false);choiceSignature=undefined;
  }
  syncConsent();
 });
 window.addEventListener('focus',syncConsent);
 window.addEventListener('pageshow',syncConsent);
 document.addEventListener('visibilitychange',syncConsent);
 command('consent','default',{ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',analytics_storage:'denied'});
 command('set','allow_enhanced_conversions',false);command('set','allow_ad_personalization_signals',false);command('set','ads_data_redaction',true);
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ready,{once:true});else ready();
})();
