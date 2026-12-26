import {marketBridgeHTML, marketBridgeText} from './market-guides.mjs';
import {homeCatalogHTML, homeCatalogText, homeCatalogCopy, homeCatalogSchema} from './home-catalog.mjs';
import {amazonShoppingHTML, amazonShoppingText, amazonSupplementHTML, amazonSupplementText} from './amazon-shopping.mjs';
import {shoppingProductsHTML, shoppingProductsText} from './shopping-products.mjs';
import {brands} from './content.mjs';
import {renderVerifiedAsinSection, verifiedAsinPlainText} from './us-asin-cards.mjs';
import {US_VERIFIED_BY_ID} from '../../collector-assets/us-verified-asins.mjs';
// Authored buying guidance. Merchant searches are categories, never vetted offers.
// Mirrors intentionally contain no affiliate URLs or tracking parameters.
export const shoppingSlugs = ['shop','shop/display-cases','shop/storage-transport','shop/plush-display','shop/collector-gifts'];
export const shoppingCopy = {
 en:{title:'Collector Display Cases, Protective Pouches & Official Brand Store Picks',intro:'Verified US Amazon.com acrylic display cases, plush keychain pouches and official POP MART, Jellycat, Sonny Angel and SMISKI listings, paired with measurement checks.',nav:'Collector Shop',hero:'Display & carry gear for your collection.',start:'Find the right buying guide',browse:'Find Amazon options',tools:'Check my series',guide:'Read the buying guide',measure:'What to measure',compare:'Compare the options',checks:'Before paying',skip:'When to skip the purchase',shop:'Find options on Amazon',searchNote:'These links open Amazon category searches. Results may include unrelated products and third-party sellers. We have not tested or verified the products returned. Check the exact listing before buying.',disclosure:'Ad · Affiliate links. As an Amazon Associate I earn from qualifying purchases.',market:'Amazon.com · United States',other:'Shopping in Germany? Read the German guide with Amazon.de links.',otherLang:'de',criteria:'What to compare',good:'Useful when',limit:'Trade-off / check',sources:'Start with the brand for the toy itself',sourceNote:'These official reference links are not affiliate links. Follow the brand’s current regional store information; a reference link does not verify stock or a seller.',method:'Our buying approach',methodBody:'These are category-selection guides, not hands-on product reviews or live deals. We do not rank untested models, invent prices or certify authenticity. Use the checks below with the actual offer, and keep an existing setup when it already works.',note:'A good buying decision can be no purchase.',fit:'Open the display fit calculator',budget:'Compare blind-box and confirmed-item budgets',home:'Home',back:'All buying guides',search:'Search Amazon.com',brand:'Official brand website',panelTitle:'Start with the job',panelBody:'A cabinet, a carrying box and a plush shelf solve different problems. Pick the one you need.',steps:['Measure the item and usable space.','Compare the construction and access.','Check the seller and delivered total.'],result:'Your next step',choose:'Find my starting point',chooser:'What are you trying to do?',options:['Show rigid figures at home','Store or carry figures','Arrange plush without squeezing it','Choose a collector gift'],show:'Show the relevant guide'},
 de:{title:'Vitrinen, Schutzboxen & Kaufberatung für Sammler',intro:'Vitrinen, Aufbewahrungsboxen und Plüschregale nach nutzbaren Innenmaßen vergleichen, dann bei Amazon Deutschland suchen.',nav:'Sammler-Zubehör',hero:'Amazon-Zubehör für deine Sammlung.',start:'Die passende Kaufberatung finden',browse:'Amazon-Optionen finden',tools:'Meine Serie prüfen',guide:'Kaufberatung lesen',measure:'Was du messen solltest',compare:'Möglichkeiten vergleichen',checks:'Vor dem Bezahlen',skip:'Wann du nichts kaufen solltest',shop:'Optionen bei Amazon finden',searchNote:'Die Links öffnen Amazon-Kategoriesuchen. Ergebnisse können unpassende Produkte und Angebote Dritter enthalten. Die gefundenen Produkte wurden von uns weder getestet noch geprüft. Vor dem Kauf das konkrete Angebot prüfen.',disclosure:'Werbung · Affiliate-Links. Als Amazon-Partner verdiene ich an qualifizierten Verkäufen.',market:'Amazon.de · Deutschland',other:'Einkauf in den USA? Die englische Beratung verlinkt Amazon.com.',otherLang:'en',criteria:'Vergleichspunkt',good:'Sinnvoll, wenn',limit:'Abwägung / Prüfung',sources:'Für das Sammlerstück bei der Marke beginnen',sourceNote:'Diese offiziellen Quellen sind keine Affiliate-Links. Den aktuellen regionalen Händlerangaben der Marke folgen; der Quellenlink bestätigt weder Bestand noch Verkäufer.',method:'So entsteht unsere Kaufberatung',methodBody:'Dies sind Auswahlhilfen für Produktarten, keine eigenen Produkttests oder Live-Angebote. Wir bewerten keine ungetesteten Modelle, erfinden keine Preise und bestätigen keine Echtheit. Die Prüfpunkte auf das konkrete Angebot anwenden und eine funktionierende Ausstattung weiterverwenden.',note:'Eine gute Kaufentscheidung kann auch „nicht kaufen“ sein.',fit:'Platz im Display berechnen',budget:'Blindbox-Budget und bestätigte Figur vergleichen',home:'Startseite',back:'Alle Kaufberatungen',search:'Bei Amazon.de suchen',brand:'Offizielle Markenwebsite',panelTitle:'Mit der Aufgabe anfangen',panelBody:'Vitrine, Transportbox und Plüschregal lösen unterschiedliche Probleme. Wähle, was du brauchst.',steps:['Stück und nutzbaren Platz ausmessen.','Aufbau und Zugriff vergleichen.','Verkäufer und Gesamtpreis prüfen.'],result:'Dein nächster Schritt',choose:'Passenden Einstieg finden',chooser:'Was möchtest du machen?',options:['Feste Figuren zu Hause ausstellen','Figuren lagern oder transportieren','Plüsch ohne Zusammendrücken aufstellen','Ein Geschenk für Sammler wählen'],show:'Passende Beratung anzeigen'},
 zh:{title:'收藏展示盒、防尘保护包与官方旗舰选品指南',intro:'按收藏展示、外出携带与官方品牌旗舰店选品对比已核验的美国站具体商品与测量指南。',nav:'收藏选品',hero:'为手里的收藏，挑选展示与保护配件。',start:'找到适合你的选购指南',browse:'查看 Amazon 选购入口',tools:'查看我的系列',guide:'阅读选购指南',measure:'先量哪些尺寸',compare:'比较不同方案',checks:'付款前核对',skip:'哪些情况下先不买',shop:'查看 Amazon 商品选项',searchNote:'下方链接打开 Amazon 商品类别搜索。结果可能包含无关商品和第三方卖家，我们未测试或核验搜索结果中的商品。请逐一核对具体商品页。',disclosure:'广告 · 联盟链接。As an Amazon Associate I earn from qualifying purchases.',market:'Amazon.com · 美国站；不保证向中国或其他地区配送',other:'在德国购买？请查看带 Amazon.de 入口的德语指南。',otherLang:'de',criteria:'比较项目',good:'适用情况',limit:'取舍与核对点',sources:'购买藏品本身，先查品牌官方渠道',sourceNote:'这些官方参考链接不含联盟佣金。请从品牌网站核对当前所在地区的店铺信息；链接本身不代表库存或卖家已获验证。',method:'我们如何提供选购建议',methodBody:'这些指南帮助选择产品类型，并非实物测评或实时优惠榜。我们不为未测试型号排名，不编造价格，也不提供真伪认证。请将下列检查项用于实际商品；已有方案满足需求时，可以继续使用。',note:'不购买，也可以是合适的决定。',fit:'打开展示空间计算器（英文）',budget:'比较盲盒与确认款预算',home:'首页',back:'全部选购指南',search:'搜索 Amazon 美国站',brand:'品牌官网',panelTitle:'先确定这次要解决什么',panelBody:'展示柜、携带箱、毛绒置物架解决的是不同问题。从你现在的需要出发。',steps:['量藏品和可用空间。','比较结构和拿取方式。','核对卖家与到手总价。'],result:'适合你的下一步',choose:'找到我的选购起点',chooser:'你想做什么？',options:['在家展示硬质公仔','收纳或携带公仔','摆放毛绒，不挤压造型','挑一份收藏礼物'],show:'显示对应指南'}
};
const guides = [
 {slug:'display-cases',queries:{en:[['Figure display cases','acrylic figure display case'],['Display risers','figure display riser']],de:[['Figurenvitrinen','Acryl Vitrine Sammelfiguren'],['Display-Stufen','Acryl Display Erhöhung Figuren']]},
  en:{title:'Display cases & risers',intro:'Compare an enclosed case, open riser or your existing shelf using usable inside dimensions and access.',summary:'For rigid figures that need a visible place at home.',measure:['Measure the widest point, depth and total height of each figure, including its base and projecting parts. A series name is not a size specification.','Measure usable inside width, depth and height. Subtract hinges, door travel and shelf supports; leave room to put a hand in and lift the figure out.','For a riser, check every tier’s depth, height and support surface. The tallest figure on the top tier must still clear the enclosure.'],rows:[['Enclosed case','You want a barrier against routine dust and accidental contact.','Doors and joints are not a dust-proof guarantee. Check inside measurements, access and closure.'],['Open riser','You want to see short figures behind the front row.','Figures remain exposed. Check tier depth and stability with the intended base.'],['Existing shelf','The pieces already fit and are easy to reach.','Rearranging may solve the problem without buying a case. Confirm the shelf’s load limit.']],checks:['Compare internal measurements rather than the headline outside dimensions. Ask the seller if only the outside size is given.','Check stated load limits, assembly, wall-anchoring instructions and the intended support surface. A fit calculation does not prove stability or safety.','Check whether risers, shelves and fixing hardware are included. Compare the delivered total and the return cost for bulky items.'],skip:'If the usable inside measurements are unknown, a lid cannot clear the tallest piece, or the shelf is already stable and sufficient, pause the purchase. “Fits 20 figures” is not a substitute for dimensions.'},
  de:{title:'Vitrinen & Display-Stufen',intro:'Vitrine, offene Stufen oder vorhandenes Regal: nutzbare Innenmaße und Zugriff entscheiden.',summary:'Für feste Figuren, die zu Hause sichtbar stehen sollen.',measure:['Breiteste Stelle, Tiefe und Gesamthöhe jeder Figur einschließlich Sockel und vorstehender Teile messen. Ein Serienname ist keine Größenangabe.','Nutzbare Innenbreite, -tiefe und -höhe messen. Scharniere, Türbewegung und Halterungen abziehen; Platz für die Hand und zum Herausheben lassen.','Bei Stufen jede Tiefe, Höhe und Auflagefläche prüfen. Die höchste Figur auf der obersten Stufe muss noch unter den Deckel passen.'],rows:[['Geschlossene Vitrine','Du möchtest gewöhnlichen Staub und versehentliche Berührungen reduzieren.','Türen und Fugen garantieren keine Staubdichtheit. Innenmaße, Zugriff und Verschluss prüfen.'],['Offene Stufen','Kleine Figuren sollen hinter der ersten Reihe sichtbar sein.','Figuren bleiben ungeschützt. Stufentiefe und Stabilität mit dem vorgesehenen Sockel prüfen.'],['Vorhandenes Regal','Die Stücke passen bereits und sind gut erreichbar.','Umstellen kann einen Neukauf ersetzen. Traglast des Regals prüfen.']],checks:['Innenmaße statt äußerer Überschriftenmaße vergleichen. Beim Verkäufer nachfragen, wenn nur Außenmaße genannt werden.','Traglast, Montage, Wandbefestigung und Untergrund prüfen. Eine Platzberechnung belegt weder Stabilität noch Sicherheit.','Prüfen, ob Stufen, Böden und Befestigungen enthalten sind. Gesamtpreis und Rücksendekosten sperriger Teile vergleichen.'],skip:'Bei unbekannten Innenmaßen, zu niedriger Abdeckung oder einem bereits ausreichenden stabilen Regal den Kauf aufschieben. „Für 20 Figuren“ ersetzt keine Maße.'},
  zh:{title:'展示柜与阶梯展示架',intro:'比较封闭展示盒、开放阶梯架和已有书架；先核对可用内尺寸与拿取空间。',summary:'适合在家展示的硬质公仔与手办。',measure:['测每件藏品最宽处、深度和总高度，包含底座与突出配件。系列名不能代替具体尺寸。','测可用内宽、内深与内高，扣除铰链、开门路径和支架，并留出伸手及提起藏品的空间。','使用阶梯架时逐层核对深度、高度和承托面积。最高一层上的藏品仍需低于外罩。'],rows:[['封闭展示柜','希望减少日常灰尘和意外碰触。','门缝不等于防尘保证。核对内尺寸、拿取方式和闭合结构。'],['开放阶梯架','希望后排的小公仔也能露出来。','藏品仍然暴露。核对阶梯深度及底座放上后的稳定性。'],['已有书架','藏品本来就能放下，也方便拿取。','重新排布可能就够用。确认书架承重。']],checks:['用内尺寸比较，不要只看商品标题中的外尺寸。只有外尺寸时先向卖家确认。','核对承重、安装、墙面固定说明和摆放表面。放得下不代表稳定或安全。','确认阶梯、隔板和固定件是否包含在内；比较含运费总价与大件退货费用。'],skip:'不知道可用内尺寸、罩子低于最高藏品，或现有架子已稳定够用时，先不买。“可放 20 只”不能替代尺寸。'}},
 {slug:'storage-transport',queries:{en:[['Divided storage boxes','adjustable divider storage box'],['Padded carrying cases','padded carrying case dividers']],de:[['Boxen mit Trennfächern','Aufbewahrungsbox verstellbare Trennwände'],['Gepolsterte Transporttaschen','Transporttasche gepolstert Trennwände']]}},
 {slug:'plush-display',queries:{en:[['Open shelf organisers','freestanding shelf organizer'],['Plush storage baskets','open storage basket plush']],de:[['Offene Regal-Einsätze','freistehender Regal Organizer'],['Körbe für Plüsch','offener Aufbewahrungskorb Plüsch']]}},
 {slug:'collector-gifts',queries:{en:[['Display accessories','figure display riser'],['Small storage organisers','adjustable divider storage box']],de:[['Display-Zubehör','Acryl Display Erhöhung Figuren'],['Kleine Aufbewahrungsboxen','Aufbewahrungsbox verstellbare Trennwände']]}}
];
Object.assign(guides[1],{
 en:{title:'Storage & transport',intro:'Separate long-term storage from a trip to a meetup. A box that stacks neatly at home is not automatically a protective carrying case.',summary:'For keeping figures organised or carrying them to an event.',measure:['Measure each piece in the orientation it will travel, with delicate ears, hands or accessories included.','Compare clear compartment dimensions after dividers and padding are fitted. Check whether the lid presses on the tallest part.','Measure the loaded box against the bag or vehicle space. Check handles, latches and the stated load limit, not just the empty-box size.'],rows:[['Divided storage box','You want separated pieces in a drawer or cupboard.','Hard dividers can still touch painted surfaces; the material and lining need checking.'],['Padded carrying case','Pieces need separation during a trip.','Padding can reduce movement but is not a drop-proof promise. Confirm compartment fit and closure.'],['Original packaging','You already have fitted packaging in good condition.','Inspect inserts, loose parts and closure. Do not assume every retail box is designed for repeated transport.']],checks:['Use the manufacturer’s care information for the exact material. Avoid adhesive, unverified cleaners and padding that may transfer colour onto the finish.','Keep pieces and removable accessories from hitting each other. Do a gentle movement check over a clear surface before carrying.','Confirm the listing’s included dividers, foam or lining, plus replacement options and return terms. “Protective” without a construction description is not enough.'],skip:'If the original packaging already holds the pieces securely, try it first. Do not buy a generic compartment box when its dimensions or contact materials are unknown; do not force a delicate piece into padding.'},
 de:{title:'Aufbewahrung & Transport',intro:'Dauerhafte Lagerung und den Weg zum Sammlertreffen getrennt betrachten. Eine stapelbare Box ist nicht automatisch ein schützender Transportkoffer.',summary:'Figuren ordnen oder zu einem Treffen mitnehmen.',measure:['Jedes Stück in der Transportposition einschließlich empfindlicher Ohren, Hände und Zubehör messen.','Freie Fachmaße nach Einbau von Trennwänden und Polsterung vergleichen. Prüfen, ob der Deckel auf den höchsten Teil drückt.','Die gefüllte Box mit Tasche oder Fahrzeugraum abgleichen. Griffe, Verschlüsse und angegebene Traglast prüfen, nicht nur die Leermaße.'],rows:[['Fächerbox','Du möchtest Stücke getrennt in Schublade oder Schrank lagern.','Harte Wände können bemalte Flächen berühren; Material und Auskleidung prüfen.'],['Gepolsterter Koffer','Stücke brauchen auf dem Weg getrennte Fächer.','Polsterung kann Bewegung reduzieren, garantiert aber keinen Fallschutz. Passform und Verschluss prüfen.'],['Originalverpackung','Passende Verpackung in gutem Zustand ist vorhanden.','Einlagen, lose Teile und Verschluss prüfen. Nicht jede Verkaufsbox eignet sich für wiederholten Transport.']],checks:['Pflegehinweise für das genaue Material beachten. Klebstoffe, ungeprüfte Reiniger und möglicherweise abfärbende Polsterung vermeiden.','Figuren und abnehmbare Teile getrennt halten. Vor dem Tragen über einer freien Fläche vorsichtig prüfen, ob sich etwas bewegt.','Enthaltene Trennwände, Schaumstoffe und Auskleidung sowie Ersatzmöglichkeiten und Rückgabe prüfen. „Schützend“ ohne Aufbauangaben reicht nicht.'],skip:'Wenn die Originalverpackung die Stücke bereits sicher hält, zuerst diese nutzen. Bei unbekannten Fachmaßen oder Kontaktmaterialien nicht auf Verdacht kaufen; empfindliche Teile nicht in Polsterung drücken.'},
 zh:{title:'收纳与外出携带',intro:'长期存放和带去交换活动是两种需求。在家便于堆叠的箱子，不一定适合保护藏品出门。',summary:'整理公仔，或带着藏品参加活动。',measure:['按实际携带姿态测每件藏品，包含脆弱的耳朵、手部和配件。','比较装好隔板与衬垫后的可用格子尺寸，检查盖子是否会压到最高部位。','核对装好后的箱子能否放进提包或车内；检查提手、锁扣与标注承重，不只看空箱尺寸。'],rows:[['分格收纳盒','希望在抽屉或柜子里分开放置。','硬隔板仍可能接触涂装面，需要核对材料与内衬。'],['带衬垫携带箱','途中需要分格并减少移动。','衬垫不是防摔承诺。检查格子适配与闭合方式。'],['原包装','已有状况良好的适配包装。','检查内托、松散配件和闭合状态。不是每种零售包装都适合反复运输。']],checks:['按具体材质的厂家护理说明处理。避免胶黏剂、未经确认的清洁剂，以及可能染色的衬垫。','让公仔和可拆配件彼此分开；外出前在空旷台面上轻微移动，检查是否晃动。','确认隔板、泡棉和内衬的实际配置，以及补购与退货条件。只有“保护性”宣传而无结构说明还不够。'],skip:'原包装能妥善固定时可先复用。格子尺寸或接触材料不明时，不要盲买通用分格盒，也不要把脆弱藏品硬挤进泡棉。'}
});
Object.assign(guides[2],{
 en:{title:'Plush display & storage',intro:'Choose a resting place around the plush’s natural shape. Do not use a rigid-figure capacity claim or squeeze a plush to make a shelf fit.',summary:'For plush toys, vinyl plush and oversized shapes.',measure:['Measure width, depth and height in the pose you intend to display, including ears, tails and any rigid face or feet.','Check shelf depth and open access. A basket’s rim and tapered sides can leave less usable room than its outside dimensions suggest.','Leave enough space to lift the item without pulling an ear, pendant loop or label. Check the support surface and any shelf installation requirements.'],rows:[['Open shelf','You want the whole shape visible and easy to reach.','Leaves the plush exposed to dust. Follow the exact product’s care guidance.'],['Open basket','You want an accessible resting place for several soft pieces.','Do not fill it so tightly that lower pieces are compressed; check lining and snag points.'],['Individual enclosure','You want a display boundary around one special piece.','Needs enough internal volume for the natural pose. An enclosure does not certify preservation or UV protection.']],checks:['Confirm the exact product and size on the brand website. Similar names can refer to different sizes or constructions.','Follow care instructions for the particular item; vinyl parts, filling, electronics and decorative components can need different care.','Read the organiser’s load and installation instructions. Keep display furniture and storage separate from claims about a safe sleep space for a child.'],skip:'Use an existing clean shelf when it holds the natural pose. Skip compression bags for a display task; do not buy around a guessed dimension or assume all plush can be washed the same way.'},
 de:{title:'Plüsch ausstellen & aufbewahren',intro:'Den Platz an die natürliche Form anpassen. Kapazitätsangaben für feste Figuren nicht übernehmen und Plüsch nicht zusammendrücken, damit er passt.',summary:'Für Stofftiere, Vinyl-Plüsch und große Formen.',measure:['Breite, Tiefe und Höhe in der gewünschten Haltung messen, einschließlich Ohren, Schwanz und fester Gesichts- oder Fußteile.','Regaltiefe und offenen Zugriff prüfen. Korbrand und schräge Seiten können den nutzbaren Platz gegenüber den Außenmaßen verkleinern.','Genug Raum zum Anheben lassen, ohne an Ohr, Schlaufe oder Etikett zu ziehen. Untergrund und Montagevorgaben prüfen.'],rows:[['Offenes Regal','Die ganze Form soll sichtbar und leicht erreichbar sein.','Plüsch bleibt Staub ausgesetzt. Pflegehinweise des konkreten Produkts beachten.'],['Offener Korb','Mehrere weiche Stücke sollen griffbereit liegen.','Nicht so voll packen, dass untere Stücke gedrückt werden. Innenfutter und mögliche Haken prüfen.'],['Einzelgehäuse','Ein besonderes Stück soll einen eigenen Ausstellungsplatz bekommen.','Genug Innenraum für die natürliche Haltung nötig. Kein Nachweis für Konservierung oder UV-Schutz.']],checks:['Genaue Ausführung und Größe auf der Markenwebsite prüfen. Ähnliche Namen können andere Größen oder Bauweisen bezeichnen.','Pflegehinweise für das einzelne Stück beachten; Vinyl, Füllung, Elektronik und Dekoration können unterschiedliche Pflege brauchen.','Traglast und Montage der Aufbewahrung lesen. Ausstellungs- und Aufbewahrungsmöbel nicht als sicheren Kinderschlafplatz darstellen.'],skip:'Ein sauberes vorhandenes Regal nutzen, wenn es die natürliche Haltung trägt. Für eine Ausstellung keine Kompressionsbeutel kaufen, keine Maße erraten und nicht alle Plüscharten gleich waschen.'},
 zh:{title:'毛绒展示与收纳',intro:'围绕毛绒自然展开的形态选空间。不要套用硬质手办的容量宣传，也不要为了放进架子而挤压造型。',summary:'适合毛绒、搪胶毛绒和不规则大尺寸藏品。',measure:['按准备展示的姿态测宽、深、高，包含耳朵、尾巴和硬质面部或脚部。','检查架子深度与拿取通道。篮子边缘与收窄的侧壁会减少实际可用空间。','留出不拉扯耳朵、挂绳和标签就能提起的余量，并核对承托面与安装要求。'],rows:[['开放置物架','希望完整展示形态且方便拿取。','仍会接触灰尘，按具体商品的护理说明处理。'],['开放收纳篮','希望多件软质藏品随手可取。','不要塞满压住底层藏品；检查内衬及勾挂位置。'],['单件展示罩','希望给一件藏品独立展示空间。','内空间须容纳自然姿态。罩子不等于保养或防紫外线认证。']],checks:['在品牌官网确认具体商品与尺寸，同名或近似名称可能对应不同体型及结构。','遵循该商品的护理说明；搪胶、填充物、电子件和装饰件可能有不同要求。','查看置物产品承重与安装说明，不将展示或收纳家具宣传为儿童安全睡眠空间。'],skip:'现有干净架子能支撑自然形态时，可以继续用。展示需求不适合压缩袋；不要猜尺寸，也不要默认所有毛绒都能用同一种方式洗。'}
});
Object.assign(guides[3],{
 en:{title:'Gifts for collectors',intro:'Start with what the recipient actually wants: a particular character, a surprise or a better way to display what they own. More boxes are not automatically a better gift.',summary:'For a thoughtful gift without guessing a series or size.',measure:['Ask for the exact brand, series, character and size, or an explicitly wanted item from their wishlist. An unmarked checklist entry is not a wish.','For an accessory, ask for a shelf measurement and the largest figure’s footprint and height. Do not infer size from a product photograph.','Set a delivered budget that includes postage and possible import costs. Leave room for the recipient’s location and return arrangements.'],rows:[['An exact wanted item','The recipient names a specific character or product.','Confirm format, condition and seller. A sealed random box does not promise that character.'],['A sealed surprise','The recipient enjoys that exact series and accepts duplicates.','Check age guidance, box format and probability statements; a secret is not guaranteed.'],['Display or storage accessory','The recipient has asked for one and supplied measurements.','Useful only if it fits their setup. Included parts and return terms matter more than a generic “collector gift” label.']],checks:['Start at the official brand store or regional directory for the toy. A marketplace name or familiar photo alone does not verify the seller.','Check suitability and age guidance on the specific product. Collector figures and small parts are not automatically suitable for young children.','Confirm delivery destination, gift receipt and return deadline with the actual seller. Do not assume holiday extensions or advertised arrival dates apply to every offer.'],skip:'If you do not know the desired series, format or space, ask first. Share a wishlist or a gift plan instead of buying another random box or an accessory that may not fit.'},
 de:{title:'Geschenke für Sammler',intro:'Mit dem tatsächlichen Wunsch beginnen: eine bestimmte Figur, eine Überraschung oder ein besserer Platz für vorhandene Stücke. Mehr Boxen sind nicht automatisch das bessere Geschenk.',summary:'Ein passendes Geschenk ohne erratene Serie oder Größe.',measure:['Nach Marke, Serie, Figur und Größe oder einem ausdrücklich gewünschten Stück fragen. Ein nicht abgehakter Listeneintrag ist kein Wunsch.','Bei Zubehör Regalmaß sowie Grundfläche und Höhe der größten Figur erfragen. Größe nicht aus einem Foto ableiten.','Ein Budget inklusive Versand und möglicher Einfuhrkosten festlegen. Lieferort und Rückgabemöglichkeiten berücksichtigen.'],rows:[['Konkreter Wunsch','Der Empfänger nennt eine bestimmte Figur oder ein Produkt.','Format, Zustand und Verkäufer prüfen. Eine versiegelte Zufallsbox verspricht diese Figur nicht.'],['Versiegelte Überraschung','Der Empfänger mag genau diese Serie und akzeptiert Doppelte.','Altersempfehlung, Boxformat und Chancen prüfen; eine Secret-Figur ist nicht garantiert.'],['Display- oder Aufbewahrungszubehör','Der Empfänger wünscht es und nennt Maße.','Nur sinnvoll, wenn es zum vorhandenen Aufbau passt. Lieferumfang und Rückgabe sind wichtiger als „Sammlergeschenk“.']],checks:['Für das Stück mit Markenwebsite oder regionalem Verzeichnis beginnen. Plattformname und vertrautes Foto bestätigen den Verkäufer nicht.','Eignung und Altershinweise des konkreten Produkts prüfen. Sammlerfiguren und Kleinteile sind nicht automatisch für kleine Kinder geeignet.','Liefergebiet, Geschenkbeleg und Rückgabefrist beim Verkäufer prüfen. Feiertagsverlängerungen oder Liefertermine nicht für jedes Angebot annehmen.'],skip:'Wenn Serie, Format oder Platz unbekannt sind, zuerst fragen. Eine Wunschliste oder einen Geschenkplan teilen, statt weitere Zufallsboxen oder unpassendes Zubehör zu kaufen.'},
 zh:{title:'送给收藏者的礼物',intro:'先确定对方真正想要的是某个角色、拆盒惊喜，还是安放现有藏品的配件。买更多盒，并不自动成为更好的礼物。',summary:'不用猜系列或尺寸，也能准备一份合适的礼物。',measure:['询问完整品牌、系列、角色与尺寸，或对方愿望单中明确想要的物品。清单里没打勾不代表想买。','送配件前询问架子尺寸，以及最大藏品的占地与高度，不从商品照片推测实际尺寸。','按含运费及可能进口费用的到手总价设预算，同时考虑收礼地区和退货安排。'],rows:[['明确想要的物品','对方说出了具体角色或商品。','核对形态、品相与卖家；随机密封盲盒不能保证指定角色。'],['密封惊喜盲盒','对方喜欢该系列，也能接受重复。','核对年龄要求、包装形式与概率说明；隐藏款不是必得。'],['展示或收纳配件','对方确实需要，并提供了尺寸。','适配现有摆放才有用；配置与退货条件比“收藏者礼物”标签重要。']],checks:['买藏品本身时从品牌官网或地区目录开始。平台名或熟悉的商品图都不能单独证明卖家可靠。','核对具体产品的适用及年龄提示，收藏公仔和小零件不自动适合低龄儿童。','向实际卖家核对配送地区、礼品凭证与退货期限，不默认所有商品都适用节日延长退货或宣传的到货日期。'],skip:'不知道对方想要的系列、形态或摆放空间时，先询问。可以分享愿望单或礼物计划，不必再买一个随机盒或不合适的配件。'}
});
const sourceURLs={
 baggeboUS:'https://www.ikea.com/us/en/p/baggebo-glass-door-cabinet-metal-white-80502998/',
 baggeboDE:'https://www.ikea.com/de/de/p/baggebo-vitrine-metall-weiss-80502998/',
 sonny:'https://www.sonnyangel.com/en/store/',
 carry:'https://www.sonnyangelstore.com/en/products/mybestiecase2',
 carryNotice:'https://www.sonnyangel.com/en/2026/05/11/sa_mybestiecase_vol2/',
 jellyDelivery:'https://jellycatecommerce.zendesk.com/hc/en-gb/articles/18387576943261-How-much-will-delivery-or-shipping-cost',
 jellyRegions:'https://jellycatecommerce.zendesk.com/hc/en-gb/articles/12755134287389-What-countries-and-regions-can-I-ship-to',
 jellyReturns:'https://jellycatecommerce.zendesk.com/hc/en-gb/articles/12754253009693-How-do-I-return-my-order'
};
const countryCopy={
 en:{title:'Start with your shopping country',intro:'Language does not decide where a store can deliver. Choose the destination first; these starting points solve different collecting jobs.',jump:'Choose a shopping country',names:['United States','Germany','United Kingdom'],checked:'Sources checked 7 November 2026. No live stock or price feed. Official links below are not affiliate links.',usTitle:'US: display the figures you already own',us:'For SMISKI and Sonny Angel displays, compare usable space, visibility and dust exposure. A glass door alone does not mean a sealed cabinet. Measure the widest figure, then compare a tabletop case, riser or cabinet.',usAction:'Compare display construction and fit',usSecond:'Check US BAGGEBO specifications',deTitle:'Germany: find the authorized route, then compare the total',de:'For Sonny Angel, the official directory assigns Germany and Austria to the Benelux distributor. Start there for the figure; compare display or carry accessories separately. Check delivery country, shipping, import charges if applicable and returns before comparing totals.',deAction:'Compare display cases in Germany (German)',deSecond:'Find Germany in the official retailer directory',ukTitle:'UK: check the exact Jellycat and delivery route',uk:'Choose the character and size first, then check the UK store and its current delivery and return information. A restock report from another country is not UK availability. If the exact item is unavailable, keep the wishlist instead of buying an unrelated accessory.',ukAction:'Open the official UK Jellycat store',ukSecond:'Read Jellycat delivery information',ukThird:'Check countries and regional sites',evidenceTitle:'A named example to check',exampleNote:'Manufacturer or retailer information; not a TDS hands-on test or a fit guarantee.',displayTitle:'IKEA BAGGEBO: glass door, mesh sides',display:'Article 805.029.98 combines a glass door with mesh construction. It is not a sealed dust barrier. Compare enclosure construction, and follow the anchoring instructions. Overall dimensions on a listing are not usable shelf dimensions.',displayLink:'IKEA US product and assembly information',displayLinkDE:'IKEA Germany product and assembly information',carryTitle:'Sonny Angel My Bestie Case: Sweet Candy',carry:'The official listing gives approximately W103 × H148 × D1.2 mm. These are pouch dimensions, not a usable interior volume. The figure is sold separately. The included HIPPERS sheet may be impossible to remove after attachment; do not assume every figure fits.',carryLink:'Official product specifications',carryNoticeLink:'Official launch and attachment warning',plushTitle:'Jellycat: choose the destination before the product link',plush:'The current delivery guidance says UK and Germany orders ship from Cambridge, UK, while the country guide directs EU orders to eu.jellycat.com. Check the selected regional site and checkout for the exact item, destination, delivery and tax treatment. No stock is verified here.',plushLink:'Official delivery guidance',plushRegionLink:'Official regional-site guidance',giftTitle:'A UK Jellycat gift: delivery and returns come first',gift:'For a date-sensitive gift, verify dispatch and delivery before paying. Jellycat’s current policy excludes personalized items from change-of-mind returns and does not offer exchanges. Check the policy applicable to your seller and destination; another shop may have different terms.',giftLink:'Official UK return conditions',giftDeliveryLink:'Official delivery options'},
 de:{title:'Mit dem Einkaufsland beginnen',intro:'Die Sprache entscheidet nicht über das Liefergebiet. Zuerst das Zielland wählen; diese Einstiege lösen unterschiedliche Sammelaufgaben.',jump:'Einkaufsland wählen',names:['USA','Deutschland','Großbritannien'],checked:'Quellen geprüft am 7. November 2026. Keine Live-Bestände oder Preise. Die folgenden offiziellen Links sind keine Affiliate-Links.',usTitle:'USA: vorhandene Figuren passend ausstellen',us:'Für SMISKI und Sonny Angel nutzbaren Platz, Sichtbarkeit und Staub vergleichen. Eine Glastür bedeutet noch keine geschlossene Vitrine. Die breiteste Figur messen und dann Tischgehäuse, Stufen oder Schrank vergleichen.',usAction:'Aufbau und Platz vergleichen',usSecond:'US-Angaben zu BAGGEBO prüfen',deTitle:'Deutschland: offiziellen Händlerweg und Gesamtkosten prüfen',de:'Das offizielle Sonny-Angel-Verzeichnis ordnet Deutschland und Österreich dem Benelux-Vertrieb zu. Dort mit der Figur beginnen, Display- oder Tragezubehör getrennt vergleichen. Lieferland, Versand, gegebenenfalls Einfuhrkosten und Rückgabe vor dem Gesamtpreis prüfen.',deAction:'Vitrinen und passende Innenmaße vergleichen',deSecond:'Deutschland im offiziellen Händlerverzeichnis finden',ukTitle:'Großbritannien: genauen Jellycat und Lieferung prüfen',uk:'Zuerst Figur und Größe wählen, dann UK-Shop, Lieferung und Rückgabe prüfen. Eine Bestandsmeldung aus einem anderen Land belegt keine UK-Verfügbarkeit. Bei fehlendem Wunschprodukt lieber die Wunschliste behalten als unpassendes Zubehör kaufen.',ukAction:'Offiziellen britischen Jellycat-Shop öffnen',ukSecond:'Jellycat-Lieferinformationen lesen',ukThird:'Länder und regionale Websites prüfen',evidenceTitle:'Ein konkretes Beispiel zum Prüfen',exampleNote:'Hersteller- oder Händlerangaben; kein eigener TDS-Test und keine Passformgarantie.',displayTitle:'IKEA BAGGEBO: Glastür und Mesh-Seiten',display:'Artikel 805.029.98 kombiniert eine Glastür mit Mesh-Konstruktion und ist keine geschlossene Staubbarriere. Aufbau vergleichen und Befestigungshinweise befolgen. Die Außenmaße des Angebots sind keine nutzbaren Fachmaße.',displayLink:'IKEA USA: Produkt und Montage',displayLinkDE:'IKEA Deutschland: Produkt und Montage',carryTitle:'Sonny Angel My Bestie Case: Sweet Candy',carry:'Offiziell angegeben sind ungefähr B103 × H148 × T1,2 mm. Das sind Taschenmaße, kein nutzbares Innenvolumen. Die Figur ist separat erhältlich. Das beiliegende HIPPERS-Blatt lässt sich nach dem Anbringen möglicherweise nicht entfernen; keine universelle Passform annehmen.',carryLink:'Offizielle Produktspezifikation',carryNoticeLink:'Offizielle Veröffentlichung und Befestigungshinweis',plushTitle:'Jellycat: erst das Lieferland, dann der Produktlink',plush:'Die aktuellen Lieferhinweise nennen Cambridge in Großbritannien als Versandort für UK- und Deutschland-Bestellungen; der Länderleitfaden verweist EU-Bestellungen auf eu.jellycat.com. Regionale Website und Checkout für Produkt, Ziel, Lieferung und Steuerbehandlung prüfen. Hier wird kein Bestand bestätigt.',plushLink:'Offizielle Lieferhinweise',plushRegionLink:'Offizielle Hinweise zu regionalen Websites',giftTitle:'Ein Jellycat-Geschenk für Großbritannien: Lieferung und Rückgabe',gift:'Bei einem festen Geschenktermin Versandvorbereitung und Zustellung vor dem Bezahlen prüfen. Die aktuelle Jellycat-Regel schließt personalisierte Ware bei bloßem Meinungswechsel aus und bietet keinen Umtausch. Die Regeln des konkreten Verkäufers und Ziellands prüfen; andere Shops können abweichen.',giftLink:'Offizielle britische Rückgabebedingungen',giftDeliveryLink:'Offizielle Lieferoptionen'},
 zh:{title:'先选实际购物国家',intro:'页面语言不等于商家配送范围。先选收货国家，再按当地渠道解决不同的收藏需求。',jump:'选择购物国家',names:['美国','德国','英国'],checked:'来源核对日期：2026 年 11 月 7 日。不提供实时库存或价格；以下官方链接均不含联盟佣金。',usTitle:'美国：先为已有公仔解决展示问题',us:'SMISKI 和 Sonny Angel 展示优先比较可用空间、可见度与灰尘暴露。有玻璃门不等于密封。先量最宽的公仔，再比较桌面罩、阶梯架或柜子。',usAction:'比较展示结构与尺寸',usSecond:'查看美版 BAGGEBO 官方规格',deTitle:'德国：先找官方渠道，再比到手总价',de:'Sonny Angel 官方目录将德国和奥地利列在 Benelux 经销区域。购买公仔先从目录出发，展示和携带配件另行比较。确认配送国家、运费、适用时的进口费用与退货规则，再比总价。',deAction:'比较德国展示柜与内尺寸（德语）',deSecond:'在官方门店目录中查找德国',ukTitle:'英国：先核对具体 Jellycat 和配送路径',uk:'先选角色与尺寸，再查英国官方店和当前配送、退货信息。其他国家的补货消息不能证明英国有货。想要的款式买不到时，可以保留愿望单，不必购买无关配件。',ukAction:'打开 Jellycat 英国官方店',ukSecond:'查看 Jellycat 配送说明',ukThird:'查看国家及地区站点说明',evidenceTitle:'可核对的具体产品示例',exampleNote:'依据厂家或商家资料；不是 TDS 实物测试，也不保证适配。',displayTitle:'IKEA BAGGEBO：玻璃门，网孔侧面',display:'货号 805.029.98 结合玻璃门和网孔结构，并非密封防尘屏障。比较结构并遵循固定安装说明。商品外尺寸不能当作隔板上的可用内尺寸。',displayLink:'IKEA 美国商品与安装资料',displayLinkDE:'IKEA 德国商品与安装资料',carryTitle:'Sonny Angel My Bestie Case：Sweet Candy',carry:'官方标注约宽 103 × 高 148 × 厚 1.2 毫米。这是袋体尺寸，并非可用内部容积；公仔需另购。配套 HIPPERS 贴片粘上后可能无法取下，也不能据此假定所有公仔都能装入。',carryLink:'官方产品规格',carryNoticeLink:'官方发布及粘贴限制',plushTitle:'Jellycat：先选收货地区，再打开商品',plush:'当前配送说明显示英国和德国订单从英国剑桥发出；国家指南将欧盟订单引导至 eu.jellycat.com。请在所选地区站和结账页核对具体商品、目的地、配送与税费。本页不确认库存。',plushLink:'官方配送说明',plushRegionLink:'官方地区站说明',giftTitle:'送往英国的 Jellycat：先确认配送与退货',gift:'有明确送礼日期时，付款前确认备货和配送时间。Jellycat 当前规则不接受个性化商品因改变主意而退货，也不提供换货。以实际卖家和收货地区适用规则为准，其他店铺可能不同。',giftLink:'英国官方退货条件',giftDeliveryLink:'官方配送选项'}
};
function countryNavigation(lang,route,hub=false){const c=countryCopy[lang];return `<nav class="shop-country-nav" aria-label="${c.jump}">${['us','de','uk'].map((code,i)=>`<a href="${hub?'':route(lang,'shop')}#country-${code}" data-shopping-country="${code}">${c.names[i]}</a>`).join('')}</nav>`;}
function countryRows(lang,route){const c=countryCopy[lang];return [
 {id:'us',title:c.usTitle,body:c.us,links:[[c.usAction,route('en','shop/display-cases')],[c.usSecond,sourceURLs.baggeboUS]]},
 {id:'de',title:c.deTitle,body:c.de,links:[[c.deAction,route('de','shop/display-cases')],[c.deSecond,sourceURLs.sonny]]},
 {id:'uk',title:c.ukTitle,body:c.uk,links:[[c.ukAction,'https://jellycat.com/'],[c.ukSecond,sourceURLs.jellyDelivery],[c.ukThird,sourceURLs.jellyRegions]]}
 ];}
export function countryHubHTML({lang,route,esc}){const c=countryCopy[lang];return `<section class="shop-countries"><h2>${c.title}</h2><p>${c.intro}</p>${countryNavigation(lang,route,true)}${countryRows(lang,route).map(r=>`<article class="shop-country-row" id="country-${r.id}" data-shopping-country-panel="${r.id}"><h3>${r.title}</h3><div><p>${r.body}</p><div class="shop-country-actions">${r.links.map(([label,url])=>`<a href="${esc(url)}">${label}</a>`).join('')}</div></div></article>`).join('')}<p class="shop-source-date">${c.checked}</p></section>`;}
export function countryHubText(lang,route,origin){const c=countryCopy[lang];return [c.title,c.intro,...countryRows(lang,route).flatMap(r=>[r.title,r.body,...r.links.map(([n,u])=>n+': '+(u.startsWith('/')?origin+u:u))]),c.checked];}
function evidenceRecord(lang,slug){const c=countryCopy[lang];return ({
 'display-cases':{title:c.displayTitle,body:c.display,links:[[c.displayLink,sourceURLs.baggeboUS],[c.displayLinkDE,sourceURLs.baggeboDE]]},
 'storage-transport':{title:c.carryTitle,body:c.carry,links:[[c.carryLink,sourceURLs.carry],[c.carryNoticeLink,sourceURLs.carryNotice]]},
 'plush-display':{title:c.plushTitle,body:c.plush,links:[[c.plushLink,sourceURLs.jellyDelivery],[c.plushRegionLink,sourceURLs.jellyRegions]]},
 'collector-gifts':{title:c.giftTitle,body:c.gift,links:[[c.giftLink,sourceURLs.jellyReturns],[c.giftDeliveryLink,sourceURLs.jellyDelivery]]}
 })[slug];}
function guideEvidenceHTML(lang,slug,esc){const c=countryCopy[lang],r=evidenceRecord(lang,slug);return `<section class="shop-evidence" data-shopping-evidence="${slug}"><h2>${r.title}</h2><p>${r.body}</p><div class="shop-country-actions">${r.links.map(([n,u])=>`<a href="${esc(u)}">${n}</a>`).join('')}</div><p class="shop-source-date">${c.exampleNote} ${c.checked}</p></section>`;}
export function guideEvidenceText(lang,slug){const c=countryCopy[lang],r=evidenceRecord(lang,slug);return [r.title,r.body,...r.links.map(([n,u])=>n+': '+u),c.exampleNote,c.checked];}

function official(lang){const labels={en:['POP MART · US','Jellycat · countries and regional sites'],de:['POP MART · USA','Jellycat · Länder und regionale Websites'],zh:['POP MART · 美国','Jellycat · 国家及地区站点']}[lang];return [[labels[0],'https://www.popmart.com/us'],['SMISKI','https://smiski.com/e/'],['Sonny Angel','https://www.sonnyangel.com/en/store/'],[labels[1],sourceURLs.jellyRegions]];}
export function merchantURL(lang,query){const de=lang==='de';return `https://www.amazon.${de?'de':'com'}/s?k=${encodeURIComponent(query)}&tag=${de?'getecoback-21':'ecoback0d-20'}`;}
function cards({lang,route,esc}){const c=shoppingCopy[lang];return `<div class="shop-categories">${guides.map((g,i)=>`<a class="shop-category" href="${route(lang,'shop/'+g.slug)}"><span class="shop-category-icon" aria-hidden="true">${['▤','▦','◒','✳'][i]}</span><h3>${esc(g[lang].title)}</h3><p>${esc(g[lang].summary)}</p><span class="shop-link-label">${c.guide}</span></a>`).join('')}</div>`;}
function disclosure(c){return `<p class="shop-disclosure">${c.disclosure}</p>`;}
function exits({lang,g,route,esc}){const c=shoppingCopy[lang],q=g.queries[lang==='de'?'de':'en'],aff=lang==='de'?'rel="sponsored nofollow noopener"':'target="_blank" rel="sponsored noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="guide_exit"';return `<section class="shop-exits" aria-label="${c.shop}"><h2>${c.shop}</h2><p class="shop-market">${c.market}</p><p>${c.searchNote}</p>${disclosure(c)}<div class="shop-merchant-links">${q.map(([label,term])=>`<a class="button" href="${esc(merchantURL(lang,term))}" ${aff} data-shopping-merchant>${esc(label)} · ${c.search}</a>`).join('')}</div><p class="shop-other-market"><a href="${route(c.otherLang,'shop/'+g.slug)}">${c.other}</a></p></section>`;}
function references({lang,esc}){const c=shoppingCopy[lang];return `<section class="shop-references"><h2>${c.sources}</h2><p>${c.sourceNote}</p><div class="shop-brand-links">${official(lang).map(([name,url])=>`<a href="${url}" rel="noopener">${esc(name)}</a>`).join('')}</div></section>`;}
const entryCopy={
 en:{tasks:'Start with your task',market:'Shopping destination',us:'United States · English',de:'Germany · Deutsch',uk:'UK · official buying routes',title:'Choose Amazon accessories by task',intro:'Compare verified US models and clearly labelled product-type searches for your collection.',more:'More buying guides'},
 de:{tasks:'Mit deiner Aufgabe beginnen',market:'Einkaufsland',us:'USA · English',de:'Deutschland · Deutsch',uk:'UK · offizielle Bezugswege',title:'Amazon-Zubehör nach Aufgabe auswählen',intro:'Produktarten und Kaufkriterien vergleichen, dann bei Amazon Deutschland suchen.',more:'Weitere Kaufberatungen'},
 zh:{tasks:'先选择要解决的问题',market:'购物地区',us:'美国 · English',de:'德国 · Deutsch',uk:'英国 · 官方购买渠道',title:'按收藏用途选择 Amazon 配件',intro:'比较已核验的美国型号，以及明确标示的商品类型搜索。',more:'更多选购指南'}
};
const taskLabels={en:['Cases & risers','Storage & carry','Plush displays','Collector gifts'],de:['Vitrinen & Stufen','Lagern & Tragen','Plüsch ausstellen','Geschenke'],zh:['展示柜与展示架','收纳与携带','毛绒展示','收藏礼物']};
function taskNavigation(lang,route,esc){return `<nav class="shop-task-nav" aria-label="${entryCopy[lang].tasks}">${guides.map((g,i)=>`<a href="${route(lang,'shop/'+g.slug)}">${esc(taskLabels[lang][i])}</a>`).join('')}</nav>`;}
function marketShortcuts(lang,route){const c=entryCopy[lang],selected=lang==='de'?'de':'en',markets=lang==='de'?['de','en']:['en','de'];return `<nav class="shop-market-shortcuts" aria-label="${c.market}"><span>${c.market}</span>${markets.map(m=>`<a href="${route(m,'shop')}#collector-corner"${m===selected?' aria-current="true"':''}>${m==='de'?c.de:c.us}</a>`).join('')}</nav>`;}

const launchpadCopy={
 en:{
  fake:'8-Point Fake Check',rarity:'Secret & Box Odds',display:'Display Fit Calculator',tracker:'Collection Tracker',where:'Where to Buy Safely',series:'Series Checklists',allTools:'All Collector Tools',
  brandsHeading:'Brand & Series Guides',brandsIntro:'Open sourced edition checks, blind-box probability tools, display-fit planners and verified official store links for each collectible line.',
  picksHeading:'Verified US Display Cases, Protective Pouches & Official Brand Store Picks',
  picksIntro:'Direct Amazon.com product listings verified against 5 anti-counterfeit and dimension gates — magnetic acrylic blind-box cases, clear PVC bag-pendant pouches, risers and official POP MART, Jellycat, Sonny Angel & SMISKI storefronts.',
  shopPicksHeading:'All 35 Verified US Collector Display & Official Brand Store Listings',
  shopPicksIntro:'Server-rendered Amazon.com product pages verified for official brand store attribution or collector display/carry fit. No fabricated prices, star ratings or stock claims.',
  guidePicksHeading:'Additional Verified US Listings for This Task',
  archiveSummary:'Open broader room, lighting & storage reference archive (1,000 models)'
 },
 de:{
  fake:'8-Punkte-Echtheitscheck',rarity:'Secret- & Box-Chancen',display:'Vitrinen-Rechner',tracker:'Sammlung verwalten',where:'Offizielle Kaufkanäle',series:'Serien-Checklisten',allTools:'Alle Sammler-Werkzeuge',
  brandsHeading:'Marken- & Serien-Guides',brandsIntro:'Quellenbasierte Editions-Prüfungen, Wahrscheinlichkeitsrechner und Stellflächen-Planer für jede Sammlermarke.',
  picksHeading:'',picksIntro:'',shopPicksHeading:'',shopPicksIntro:'',guidePicksHeading:'',
  archiveSummary:'Weiteren Referenzkatalog für Aufbewahrung, Beleuchtung & Raum öffnen (1.000 Modelle)'
 },
 zh:{
  fake:'8 步真伪核对',rarity:'隐藏款与端盒概率',display:'展示空间计算器',tracker:'本地收藏清单',where:'官方安全渠道指南',series:'系列图鉴核对表',allTools:'全部收藏工具',
  brandsHeading:'热门潮玩品牌与系列指南',brandsIntro:'查看各品牌系列规格、独立抽盒概率计算器、展示柜内尺寸测算与官方旗舰渠道说明。',
  picksHeading:'已核验美国站防尘展示盒、外出挂件包与官方品牌旗舰店选品',
  picksIntro:'通过五道防伪归属与有效性核验的 Amazon 美国站直达商品页：磁吸亚克力盲盒展示盒、透明 PVC 搪胶毛绒保护包、阶梯架，以及 POP MART、Jellycat、Sonny Angel、SMISKI 官方店商品。',
  shopPicksHeading:'全部 35 款已核验美国站收藏展示配件与官方旗舰选品',
  shopPicksIntro:'服务端直出 Amazon 美国站具体商品链接，核验官方品牌旗舰归属与展示收纳尺寸提示，不虚构价格、评分或库存。',
  guidePicksHeading:'该用途更多已核验美国站选品',
  archiveSummary:'展开更多空间收纳与照明参考归档（1,000 款型号）'
 }
};

const SERIES_CARD_META = Object.freeze({
 labubu: {
  en: {badge:'15–17cm Plush & Blind Box', pain:'Separate vinyl plush pendants from PVC figures before sizing a pouch or case.', action:'Guide & fake check'},
  de: {badge:'15–17 cm Plüsch & Blindbox', pain:'Vinyl-Plüsch-Anhänger und feste Figuren getrennt vermessen und auf Echtheit prüfen.', action:'Guide & Echtheit'},
  zh: {badge:'15–17cm 搪胶毛绒与盲盒', pain:'先区分搪胶挂件与常规手办形态，再选保护包与防伪核对。', action:'查看指南与防伪'}
 },
 'sonny-angel': {
  en: {badge:'7.5cm Mini Figures', pain:'Verify authorized regional sellers and compare sealed box vs. confirmed Hippers.', action:'Guide & odds'},
  de: {badge:'7,5 cm Mini-Figuren', pain:'Autorisierte Händler prüfen und versiegelte Boxen von Hippers trennen.', action:'Guide & Chancen'},
  zh: {badge:'7.5cm 迷你公仔', pain:'先核对官方授权目录，再区分常规盲盒与 Hippers 粘贴款。', action:'查看指南与概率'}
 },
 smiski: {
  en: {badge:'5–7cm Glow Figures', pain:'Measure sitting/lifting poses and track 6 regular styles per series without duplicates.', action:'Checklists & odds'},
  de: {badge:'5–7 cm Leuchtfiguren', pain:'Sitz- und Hebeposen korrekt ausmessen und alle 6 Standardposen je Serie tracken.', action:'Checklisten & Chancen'},
  zh: {badge:'5–7cm 夜光角落公仔', pain:'按坐姿与举物姿态测占地，并用清单跟踪各系列 6 款常规造型。', action:'查看清单与概率'}
 },
 skullpanda: {
  en: {badge:'8–17cm Designer Series', pain:'PVC figure series and plush pendants need completely different dustproof clearances.', action:'Guide & fit'},
  de: {badge:'8–17 cm Designer-Serien', pain:'Figurenserien und Plüsch-Anhänger brauchen völlig unterschiedliche Innenmaße.', action:'Guide & Maße'},
  zh: {badge:'8–17cm 设计师系列', pain:'常规手办与毛绒挂件高度差异大，展示盒内净高需分开测算。', action:'查看指南与空间'}
 },
 jellycat: {
  en: {badge:'18–31cm Soft Plush', pain:'Same character ships in Little/Medium/Large — check pose depth so ears are not squished.', action:'Size & fit guide'},
  de: {badge:'18–31 cm Weichplüsch', pain:'Derselbe Name erscheint in mehreren Größen — volle Standfläche ohne Drücken prüfen.', action:'Größe & Platz'},
  zh: {badge:'18–31cm 软质毛绒', pain:'同名款式分多档尺寸，按自然坐高与耳朵宽度留足展示空间。', action:'查看尺寸指南'}
 },
 hirono: {
  en: {badge:'7–9cm Scene Figures', pain:'Wide scene props need deeper shelf steps; separate whole-set odds from loose boxes.', action:'Guide & odds'},
  de: {badge:'7–9 cm Szenenfiguren', pain:'Breite Requisiten brauchen tiefere Stufen; Komplettset und Einzelboxen getrennt bewerten.', action:'Guide & Chancen'},
  zh: {badge:'7–9cm 场景角色手办', pain:'带场景道具的款式占地更深，端盒与散盒适用不同概率模型。', action:'查看指南与概率'}
 },
 dimoo: {
  en: {badge:'7–9cm Themed Series', pain:'Keep exact theme names separate in your checklist so tall hats clear magnetic case lids.', action:'Guide & odds'},
  de: {badge:'7–9 cm Themenserien', pain:'Genauen Themennamen trennen, damit hohe Hüte unter den Vitrinendeckel passen.', action:'Guide & Chancen'},
  zh: {badge:'7–9cm 主题手办系列', pain:'记录完整主题系列名，并提前为帽子与头部装饰预留内高余量。', action:'查看指南与概率'}
 },
 molly: {
  en: {badge:'7.5cm 100% / 400% Scale', pain:'Match 100% vs. 400% percentage scale and tiered Basic/Regular/Special/Secret box odds.', action:'Guide & scale'},
  de: {badge:'7,5 cm 100 % / 400 %', pain:'100-%- und 400-%-Maßstab sowie abgestufte Verpackungsquoten exakt abgleichen.', action:'Guide & Maßstab'},
  zh: {badge:'7.5cm 100% / 400% 比例', pain:'区分 100% 与 400% 尺寸比例，以及分级概率标注而非等概率。', action:'查看指南与比例'}
 }
});

function brandGridHTML({lang,route,esc}){
 const lc=launchpadCopy[lang];
 const ordered=['labubu','sonny-angel','smiski','skullpanda','jellycat','hirono','dimoo','molly'].map(id=>brands.find(b=>b.id===id)).filter(Boolean);
 return `<section class="home-brand-launchpad" id="collections" aria-labelledby="home-brands-heading"><header class="tds-section-header"><p class="tds-section-kicker">${lang==='zh'?'按热门系列直达':lang==='de'?'Nach Serie starten':'Start by Series'}</p><h2 id="home-brands-heading">${esc(lc.brandsHeading)}</h2><p class="us-verified-intro">${esc(lc.brandsIntro)}</p></header><div class="tds-series-grid">${ordered.map(b=>{const m=SERIES_CARD_META[b.id]?.[lang]||{badge:b[lang].type,pain:b[lang].intro,action:'Open guide'};return `<article class="tds-series-card" data-brand-card="${esc(b.id)}"><span class="tds-series-badge">${esc(m.badge)}</span><h3><a class="tds-series-link" href="${route(lang,'brands/'+b.id)}">${esc(b.name)}</a></h3><p class="tds-series-pain">${esc(m.pain)}</p><span class="tds-series-go" aria-hidden="true">${esc(m.action)} →</span></article>`;}).join('')}</div></section>`;
}

function heroQuickFinderHTML({lang,esc,route}){
 const isDE=lang==='de',isZH=lang==='zh';
 const amzDisclosure=isDE?'Anzeige · Amazon-Affiliate-Link (*)':isZH?'广告 · Amazon 联盟链接 (*)':'Ad · Amazon affiliate link (*)';
 const bundleHref=isDE?merchantURL('de','Museum Gel Haftknete Sammelfiguren'):US_VERIFIED_BY_ID['clear-museum-mounting-gel'].dpUrl;
 const bundleAttrs=isDE
  ?'rel="sponsored nofollow noopener" data-amz-slot="bundle-tip"'
  :'target="_blank" rel="sponsored noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="product_card" data-amz-slot="bundle-tip" data-shopping-item="clear-museum-mounting-gel" data-shopping-placement="card" data-shopping-destination';
 const bundleTipText=isDE
  ?'Warenkorb-Tipp: Klares Museums-Gel / Staubpflege-Set (ca. 8–14 € Richtwert) gleich mitbestellen, damit Figuren sicher stehen'
  :isZH
  ?'同购物车连带建议：顺手加入透明博物馆防倒胶／防尘护理套装（约 $8–$14 预算区间），防止手办倾倒'
  :'Same-Cart Collector Tip: Add clear museum gel / dust-care kit ($8–$14 range) so figures never tip over';
 const bundleCta=isDE?'Auf Amazon.de prüfen ↗ *':isZH?'顺手加入 Amazon 购物车 ↗ *':'Add to same Amazon cart ↗ *';

 const presets=[
  {
   id:'plush-pendant',
   itemId:'pvc-plush-pendant-pouch',
   deQuery:'PVC Schutzhuelle 17cm Pluesch Anhaenger Tasche',
   official:false,
   label:isDE?'15–17 cm Plüsch-Anhänger':isZH?'15–17cm 搪胶毛绒挂件':'15–17cm Plush Pendant',
   fitTag:isDE?'Passt ≤17 cm · Klare PVC-Schutzhülle':isZH?'适配 ≤17cm · 19×10.6cm 透明保护袋':'Fits ≤17cm Plush · 19 × 10.6 cm Inner Bag',
   title:isDE?'Klare PVC-Schutztasche mit Karabiner (19 cm)':isZH?'19cm 拉链透明 PVC 搪胶毛绒防尘保护袋':'Clear PVC Plush Pendant Protective Carry Pouch (19 cm)',
   reason:isDE?'Schützt Vinyl-Gesichter und Plüsch am Rucksack vor Abrieb und Regen — Ohrenhöhe inkl. Ring prüfen.'
    :isZH?'拉链透明防尘外袋带钥匙扣，防止包挂出门摩擦搪胶面部涂装；量含耳朵总高。'
    :'Zippered waterproof PVC carry case with keychain clip shields vinyl faces & fur from bag scuffs (doll not included).',
   guideHref:route(lang,'shop/plush-display'),
   guideLabel:isDE?'Plüsch-Maßtipps':'Plush fit guide'
  },
  {
   id:'standard-figure',
   itemId:'magnetic-case-3tier',
   deQuery:'Acryl Vitrine 3 Stufen Magnetisch Sammelfiguren Staubschutz',
   official:false,
   label:isDE?'7–10 cm Standard-Figur':isZH?'7–10cm 常规盲盒手办':'7–10cm Standard Figure',
   fitTag:isDE?'3-stufig · Magnetische Fronttür':isZH?'三层可拆阶梯 · 磁吸防尘门':'3-Tier Enclosed · Removable Step Risers',
   title:isDE?'Magnetische 3-Stufen-Acrylvitrine (staubgeschützt)':isZH?'磁吸前开三层透明亚克力盲盒展示盒':'Magnetic Dustproof 3-Tier Clear Acrylic Blind-Box Case',
   reason:isDE?'Hält 12er-Serien (Sonny Angel, SMISKI, DIMOO) staubfrei mit abnehmbaren Stufen für hohe Hüte.'
    :isZH?'适合整套 6–12 只盲盒公仔防尘陈列，可拆阶梯适配高帽或场景底座。'
    :'Magnetic front door blocks routine dust for Sonny Angel, SMISKI & POP MART lineups; steps remove for taller pieces.',
   guideHref:route(lang,'shop/display-cases'),
   guideLabel:isDE?'Vitrinen-Check':'Display case guide'
  },
  {
   id:'cabinet-riser',
   itemId:'wide-cabinet-step-riser',
   deQuery:'Acryl Display Stufen 30cm 3 Etagen Vitrine',
   official:false,
   label:isDE?'Mehrstufige Vitrine / Stufe':isZH?'多层玻璃柜阶梯架':'Multi-Tier Cabinet Riser',
   fitTag:isDE?'~30 cm breit · 3 Etagen für Glasvitrinen':isZH?'12 英寸宽版 · 适配玻璃展示柜':'12 in Wide · 3-Tier Shelf Step Riser',
   title:isDE?'Breite 3-Etagen-Acrylstufe für BLÅLIDEN / Billy':isZH?'12 英寸宽版三层透明亚克力玻璃柜阶梯架':'Wide 12" 3-Tier Clear Acrylic Cabinet Step Riser',
   reason:isDE?'Hebt hintere Figurenreihen in Glasvitrinen sauber an — Fachbreite und Kopffreiheit vorher messen.'
    :isZH?'拉高玻璃柜后排手办视线不遮挡；安装前撕除双面保护膜并核对层板净宽。'
    :'Elevates back rows inside IKEA BLÅLIDEN, BAGGEBO or Billy shelves so every face stays visible without crowding.',
   guideHref:route(lang==='de'?'de':'en','display-calculator'),
   guideLabel:isDE?'Platz berechnen':'Shelf fit calculator'
  },
  {
   id:'official-store',
   itemId:'popmart-labubu-1',
   deQuery:'POP MART THE MONSTERS Blind Box offiziell',
   official:true,
   label:isDE?'Echtheit & offizieller Shop':isZH?'真伪鉴别与官方旗舰店':'Spot Fakes & Official Store',
   fitTag:isDE?'Verkäufer-Check · Nur autorisierte Quellen':isZH?'5 道防伪归属核验 · 认准 Sold by POP MART':'5-Gate Store Verified · Confirm "Sold by POP MART"',
   title:isDE?'Offizielle POP MART THE MONSTERS Blind Box prüfen':isZH?'POP MART 美国官方店 — THE MONSTERS 正品直达':'POP MART Official Store — THE MONSTERS Sealed Blind Box',
   reason:isDE?'Vor dem Kauf Händlerangabe prüfen und unsere 8-Punkte-Echtheitsliste gegen Fälschungen nutzen.'
    :isZH?'避开第三方假货溢价：已核验官方品牌栏，结账前核对 Sold by 并配合 8 步真伪检查。'
    :'Skip counterfeit resellers: verified POP MART Storefront attribution. Always confirm "Sold by POP MART" in the Buy Box.',
   guideHref:route(lang==='de'?'de':'en','fake-check'),
   guideLabel:isDE?'8-Punkte-Check':'8-Point Fake Check'
  }
 ];

 const heading=isDE?'2-Klick-Größen- & Echtheits-Finder':isZH?'2 步盲盒尺寸与正品渠道秒查器':'2-Click Size & Authenticity Quick-Finder';
 const step1Label=isDE?'Schritt 1 · Was brauchst du jetzt?':isZH?'第 1 步 · 选择当前收藏需求':'Step 1 · Pick your collector need';
 const step2Label=isDE?'Schritt 2 · Passende Empfehlung':isZH?'第 2 步 · 匹配防尘／正品方案':'Step 2 · Instant verified match';

 const stepButtons=presets.map((p,i)=>`<button type="button" class="tds-finder-pill" data-finder-step="${p.id}" aria-pressed="${i===0?'true':'false'}">${esc(p.label)}</button>`).join('');
 const panels=presets.map((p,i)=>{
  const verified=US_VERIFIED_BY_ID[p.itemId];
  const href=isDE?merchantURL('de',p.deQuery):verified.dpUrl;
  const ctaText=p.official
   ?(isDE?'Offiziellen Shop auf Amazon.de suchen ↗ *':isZH?'在 Amazon 官方店核验 ↗ *':'Verify Official Store on Amazon ↗ *')
   :(isDE?'Bei Amazon.de suchen ↗ *':isZH?'前往 Amazon.com 查看 ↗ *':'Check on Amazon ↗ *');
  const linkAttrs=isDE
   ?'rel="sponsored nofollow noopener" data-amz-slot="hero-finder" data-shopping-merchant'
   :`target="_blank" rel="sponsored noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="product_card" data-amz-slot="hero-finder" data-shopping-item="${esc(p.itemId)}" data-shopping-placement="card" data-shopping-destination`;
  return `<div class="tds-finder-panel" data-finder-panel="${p.id}"${i===0?'':' hidden'}><div class="tds-finder-panel-head"><span class="tds-finder-fit">${esc(p.fitTag)}</span><a class="tds-finder-inline-guide" href="${esc(p.guideHref)}">${esc(p.guideLabel)} →</a></div><h3>${esc(p.title)}</h3><p class="tds-finder-reason">${esc(p.reason)}</p><a class="button amz-cta" href="${esc(href)}" ${linkAttrs}>${esc(ctaText)}</a><p class="tds-ftc-micro">${esc(amzDisclosure)}</p></div>`;
 }).join('');

 return `<aside class="tds-hero-finder" data-hero-finder aria-label="${esc(heading)}"><div class="tds-finder-header"><h2 class="tds-finder-kicker">${esc(heading)}</h2><p class="tds-finder-step-label">${esc(step1Label)}</p></div><div class="tds-finder-pills" role="group" aria-label="${esc(step1Label)}">${stepButtons}</div><div class="tds-finder-result" aria-live="polite"><p class="tds-finder-step-label">${esc(step2Label)}</p>${panels}</div><div class="tds-bundle-tip"><p><strong>💡</strong> ${esc(bundleTipText)}</p><a class="tds-bundle-link" href="${esc(bundleHref)}" ${bundleAttrs}>${esc(bundleCta)}</a><span class="tds-ftc-micro">${esc(amzDisclosure)}</span></div></aside>`;
}

function brandGridText(lang,route,origin){
 const lc=launchpadCopy[lang];
 const ordered=['labubu','sonny-angel','smiski','skullpanda','jellycat','hirono','dimoo','molly'].map(id=>brands.find(b=>b.id===id)).filter(Boolean);
 return [lc.brandsHeading,lc.brandsIntro,...ordered.map(b=>`${b.name}: ${origin}${route(lang,'brands/'+b.id)} — ${b[lang].intro}`)];
}

const decisionCopy={
 en:{title:'Before you compare',details:'Measurements and when to skip buying',
  'display-cases':'Start with the shelf you own. Measure the whole figure and usable inside space, not the cabinet’s outside dimensions. Keep your setup if it already works.',
  'storage-transport':'Decide whether you need indoor storage, carrying or shipping protection. Check usable inside space and padding room; a display pouch is not a tested shipping case.',
  'plush-display':'Measure the full pose, including ears and tail. Use a shelf with room for the plush without squeezing it; a figure riser may not suit a soft toy.',
  'collector-gifts':'Confirm the recipient’s series, size and existing collection first. If you cannot check duplicates or fit, keep the gift undecided rather than guessing.'},
 de:{title:'Vor dem Vergleich',details:'Maße und Gründe, nichts zu kaufen',
  'display-cases':'Beginne mit dem vorhandenen Regal. Miss die ganze Figur und den nutzbaren Innenraum, nicht die Außenmaße der Vitrine. Behalte eine passende Lösung.',
  'storage-transport':'Kläre zuerst: Aufbewahren im Haus, Mitnehmen oder Versand? Prüfe Innenraum und Platz für Polsterung; eine Figurentasche ist kein geprüfter Versandbehälter.',
  'plush-display':'Miss die ganze Haltung einschließlich Ohren und Schwanz. Das Regal soll Platz ohne Zusammendrücken bieten; Figurenstufen passen nicht unbedingt zu weichem Plüsch.',
  'collector-gifts':'Prüfe zuerst Serie, Größe und vorhandene Sammlung der beschenkten Person. Sind doppelte Figuren oder Passform unklar, entscheide nicht auf Verdacht.'},
 zh:{title:'比较前，先确认需求',details:'展开测量清单与暂时不买的理由',
  'display-cases':'先看已有层架是否够用。测量公仔完整外形和可用内空间，不要把柜子外尺寸当作可用空间。现有方案适用时，可以继续使用。',
  'storage-transport':'先区分室内收纳、随身携带和邮寄运输。核对可用内空间与缓冲余量；展示携带袋不等于经过测试的运输保护箱。',
  'plush-display':'量完整姿态，包括耳朵和尾巴。让架面留出不挤压毛绒的空间，硬质公仔的展示台未必适合软质玩偶。',
  'collector-gifts':'先确认对方的系列、尺寸和已有收藏。无法核对重复款或是否适配时，可以暂缓决定，不必凭猜测下单。'}
};
function decisionStart({lang,g,toolURL,esc}){
 const c=shoppingCopy[lang],d=decisionCopy[lang],named=['display-cases','storage-transport'].includes(g.slug);
 return `<section class="shop-decision-start" aria-label="${d.title}"><h2>${d.title}</h2><p data-shopping-decision>${esc(d[g.slug])}</p><nav aria-label="${c.result}"><a class="button primary" href="#amazon-shopping">${c.shop}</a><a class="button" data-shopping-compare-jump href="#${named?'shopping-products':'buying-options'}">${c.compare}</a><a class="button" href="${toolURL}">${g.slug==='collector-gifts'?c.budget:c.fit}</a></nav></section>`;
}
function collectorCorner({lang,route,esc,compact=false}){const c=shoppingCopy[lang],h=homeCatalogCopy(lang);return `<section class="home-collector-corner" id="collector-corner"><header><h2>${h.collector}</h2><p>${h.collectorIntro}</p></header>${taskNavigation(lang,route,esc)}${amazonShoppingHTML({lang,route,esc,guides,merchantURL,disclosure:c.disclosure,compactCards:compact})}${amazonSupplementHTML(lang)}${shoppingProductsHTML({lang,route,esc,compact,showIntro:compact})}</section>`;}

export function shoppingHomeHTML({lang,route,esc}){
 const c=shoppingCopy[lang],h=homeCatalogCopy(lang),lc=launchpadCopy[lang];
 const toolLang=lang==='de'?'de':'en';
 const catalogue=route(lang,'shop');
 const heroAnchors=`<a class="button tds-secondary-btn" href="${route(toolLang,'fake-check')}">${esc(lc.fake)}</a><a class="button tds-secondary-btn" href="${route(toolLang,'display-calculator')}">${esc(lc.display)}</a><a class="button tds-secondary-btn" href="${route(toolLang,'rarity')}">${esc(lc.rarity)}</a><a class="button tds-secondary-btn" href="${route(toolLang,'where-to-buy')}">${esc(lc.where)}</a>`;
 const trustNote=lang==='de'
  ?'Unabhängige Sammler-Daten · 0 Fake-Preise · Gratis-Tools'
  :lang==='zh'
  ?'独立潮玩规格核验台 · 零虚构价格 · 免费本地工具'
  :'Independent Collector Desk · Zero Fake Prices · Free Tools';
 const hero=`<section class="shop-hero tds-hero-grid"><div class="tds-hero-copy"><p class="tds-hero-kicker">${esc(trustNote)}</p><h1>${esc(h.homeTitle)}</h1><p class="shop-lead">${esc(h.homeIntro)}</p><nav class="tds-hero-anchors" aria-label="${esc(lc.allTools)}">${heroAnchors}</nav></div>${heroQuickFinderHTML({lang,esc,route})}</section>`;
 const verifiedShelf=renderVerifiedAsinSection({target:'home',lang,sectionId:'verified-us-picks',heading:lc.picksHeading,intro:lc.picksIntro,withShoppingItemAttrs:true,placement:'card',maxItems:16,withShelfTabs:true,amzSlot:'featured-shelf'});
 const bottomToolsNav=`<nav class="tds-bottom-tools" aria-label="${esc(lc.allTools)}"><a class="button tds-secondary-btn" href="${route(toolLang,'collection-tracker')}">${esc(lc.tracker)}</a><a class="button tds-secondary-btn" href="${route(lang,'series')}">${esc(lc.series)}</a><a class="button tds-secondary-btn" href="${route(lang,'collector-tools')}">${esc(lc.allTools)}</a><a class="button tds-secondary-btn" href="${catalogue}">${esc(c.nav)}</a></nav>`;
 return `${hero}${marketShortcuts(lang,route)}${brandGridHTML({lang,route,esc})}${verifiedShelf}${collectorCorner({lang,route,esc,compact:true})}<section class="shop-home-check"><h2>${c.checks}</h2><p>${c.methodBody}</p>${bottomToolsNav}</section>`;
}
export function shoppingHomeText(lang,route,origin){
 const c=shoppingCopy[lang],h=homeCatalogCopy(lang),lc=launchpadCopy[lang],toolLang=lang==='de'?'de':'en';
 return [
  c.title,h.homeTitle,h.homeIntro,
  `${lc.fake}: ${origin}${route(toolLang,'fake-check')}`,
  `${lc.rarity}: ${origin}${route(toolLang,'rarity')}`,
  `${lc.display}: ${origin}${route(toolLang,'display-calculator')}`,
  `${lc.tracker}: ${origin}${route(toolLang,'collection-tracker')}`,
  `${lc.where}: ${origin}${route(toolLang,'where-to-buy')}`,
  `${lc.series}: ${origin}${route(lang,'series')}`,
  `${lc.allTools}: ${origin}${route(lang,'collector-tools')}`,
  ...brandGridText(lang,route,origin),
  ...verifiedAsinPlainText({target:'home',lang,heading:lc.picksHeading,maxItems:16}),
  c.disclosure,h.collector,h.collectorIntro,
  ...guides.map(g=>g[lang].title+': '+origin+route(lang,'shop/'+g.slug)),
  ...amazonShoppingText({lang,guides}),
  ...amazonSupplementText(lang),
  ...shoppingProductsText({lang,route,origin,compact:true}),
  c.methodBody,countryCopy[lang].title,
  ...['us','de','uk'].map((code,i)=>countryCopy[lang].names[i]+': '+origin+route(lang,'shop')+'#country-'+code)
 ];
}
export function buildShopping({emit,route,esc,locales,origin}){
 for(const lang of Object.keys(locales)){const c=shoppingCopy[lang],h=homeCatalogCopy(lang),lc=launchpadCopy[lang];
  const verifiedShopShelf=renderVerifiedAsinSection({target:'shop',lang,sectionId:'verified-us-shop-picks',heading:lc.shopPicksHeading,intro:lc.shopPicksIntro,withShoppingItemAttrs:true,placement:'card',maxItems:35});
  const archiveBlock=`<details class="shop-general-archive"><summary>${esc(lc.archiveSummary)}</summary>${homeCatalogHTML({lang,route,esc,merchantURL,disclosure:c.disclosure,summaryOnly:lang!=='de'})}</details>`;
  const hub=`<nav class="breadcrumb"><a href="${route(lang)}">${c.home}</a><span>/</span><span>${c.nav}</span></nav><section class="shop-hub-intro"><h1>${h.hubTitle}</h1><p class="shop-lead">${h.hubIntro}</p><p class="home-collector-shortcut"><a href="#collector-corner">${h.collector} →</a></p></section>${marketShortcuts(lang,route)}${verifiedShopShelf}${collectorCorner({lang,route,esc})}${countryHubHTML({lang,route,esc})}${archiveBlock}<section class="shop-method"><h2>${c.method}</h2><p>${c.methodBody}</p><ol>${c.steps.map(x=>`<li>${x}</li>`).join('')}</ol></section>${references({lang,esc})}`;
  emit(lang,'shop',c.title,c.intro,hub,[h.hubTitle,h.hubIntro,...verifiedAsinPlainText({target:'shop',lang,heading:lc.shopPicksHeading,maxItems:35}),c.disclosure,h.collector,h.collectorIntro,...amazonShoppingText({lang,guides}),c.methodBody,...guides.map(g=>g[lang].title+': '+origin+route(lang,'shop/'+g.slug)),...amazonSupplementText(lang),...shoppingProductsText({lang,route,origin}),...countryHubText(lang,route,origin),...homeCatalogText({lang,route,origin}),c.sourceNote,...official(lang).map(([n,u])=>n+': '+u)],[homeCatalogSchema({lang,route,origin})],'2026-12-07');
  for(const g of guides){const d=g[lang],slug='shop/'+g.slug,tool=g.slug==='collector-gifts'?'collecting/budget':lang==='de'?'de/display-calculator':'display-calculator',toolURL=g.slug==='collector-gifts'?route(lang,tool):'/'+tool;
   const supplemental=shoppingProductsHTML({lang,route,esc,category:g.slug});
   const guideVerified=renderVerifiedAsinSection({target:slug,lang,sectionId:'verified-guide-picks',heading:lc.guidePicksHeading,withShoppingItemAttrs:true,placement:'guide',maxItems:12});
   const title=lang==='zh'?'Amazon '+d.title:lang==='de'?d.title+' bei Amazon':d.title+' on Amazon';
   const body=`<nav class="breadcrumb"><a href="${route(lang)}">${c.home}</a><span>/</span><a href="${route(lang,'shop')}">${c.back}</a></nav><section class="shop-guide-hero"><h1>${esc(title)}</h1><p class="shop-lead">${esc(d.intro)}</p></section>${decisionStart({lang,g,toolURL,esc})}${amazonShoppingHTML({lang,route,esc,guides,merchantURL,disclosure:c.disclosure,guide:g})}${guideVerified}<details class="shop-measure-details" id="measure-before-buying"><summary>${decisionCopy[lang].details}</summary><div class="shop-guide-layout"><section class="shop-measure"><h2>${c.measure}</h2><ol>${d.measure.map(x=>`<li>${esc(x)}</li>`).join('')}</ol><a class="button" href="${toolURL}">${g.slug==='collector-gifts'?c.budget:c.fit}</a></section><aside class="shop-no-buy"><h2>${c.skip}</h2><p>${esc(d.skip)}</p></aside></div></details><section class="shop-compare" id="buying-options"><h2>${c.compare}</h2><div class="shop-table-wrap" role="region" aria-label="${c.compare}" tabindex="0"><table><thead><tr><th scope="col">${c.criteria}</th><th scope="col">${c.good}</th><th scope="col">${c.limit}</th></tr></thead><tbody>${d.rows.map(row=>`<tr><th scope="row">${esc(row[0])}</th><td>${esc(row[1])}</td><td>${esc(row[2])}</td></tr>`).join('')}</tbody></table></div></section>${supplemental?amazonSupplementHTML(lang)+supplemental:''}${guideEvidenceHTML(lang,g.slug,esc)}<section class="shop-checks"><h2>${c.checks}</h2><ul>${d.checks.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></section>${g.slug==='collector-gifts'||g.slug==='plush-display'?references({lang,esc}):''}<details class="shop-method"><summary>${c.method}</summary><p>${c.methodBody}</p></details><nav class="shop-related" aria-label="${c.back}">${guides.filter(x=>x!==g).map(x=>`<a href="${route(lang,'shop/'+x.slug)}">${esc(x[lang].title)}</a>`).join('')}</nav>`;
   emit(lang,slug,title,d.intro,body,[d.intro,decisionCopy[lang].title,decisionCopy[lang][g.slug],...amazonShoppingText({lang,guides,guide:g}),...verifiedAsinPlainText({target:slug,lang,heading:lc.guidePicksHeading,maxItems:12}),c.disclosure,c.measure,...d.measure,c.skip,d.skip,origin+route(lang,slug)+'#measure-before-buying',origin+toolURL,c.compare,...d.rows.map(r=>r.join(' — ')),...(supplemental?amazonSupplementText(lang):[]),...shoppingProductsText({lang,route,origin,category:g.slug}),...guideEvidenceText(lang,g.slug),c.checks,...d.checks,c.methodBody,...(g.slug==='collector-gifts'||g.slug==='plush-display'?[c.sources,c.sourceNote,...official(lang).map(([n,u])=>n+': '+u)]:[]),c.back+': '+origin+route(lang,'shop')],[],'2026-12-07');
  }
 }
}
