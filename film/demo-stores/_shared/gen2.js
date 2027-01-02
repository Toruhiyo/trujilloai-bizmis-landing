// Each demo store's Gen 2.0 clerk, as the widget's init fields. The character is the store's old one (Adrian and Mia have
// no 2.0 version: Omar at Northpeak, Carmen at Liora, Leila at Atelier Noor), in clothes that suit what it sells.
// The stores that speak in the run wear a character that fits their voice (Oriol 2027-01-02): Kettle & Crow is a young man,
// Copperleaf a man in his forties; no speaking store repeats a character.
// 'shop' = the store's colour; the chest, where the logo goes, always wears it.
(() => {
  const MODELS = 'https://cdn.bizmis.ai/common/avatars/v2/models/';
  const WHITE = '#F7F6F4';
  const DARK = '#262627';
  const PARTS = {
    hoodie: { UPPERBODY_Shirt: 'shop', UPPERBODY_Cords: WHITE },
    polo: { UPPERBODY_Shirt: 'shop', UPPERBODY_Shirt_Collar: 'shop' },
    raglan: { UPPERBODY_Shirt: 'shop', UPPERBODY_Tee: WHITE },
    tunic: { UPPERBODY_Shirt: 'shop', UPPERBODY_Trim: WHITE },
    apron: { UPPERBODY_Shirt: 'shop', UPPERBODY_Tee: WHITE },
    bomber: { UPPERBODY_Jacket: DARK, UPPERBODY_Shirt: 'shop' },
    shirt: { UPPERBODY_Shirt: 'shop' },
    vest: { UPPERBODY_Shirt: 'shop', UPPERBODY_Linen: WHITE },
    blazer: { UPPERBODY_Jacket: DARK, UPPERBODY_Shirt: 'shop' },
    cardigan: { UPPERBODY_Shirt: '#F4F0EA', UPPERBODY_Tee: 'shop' },
    turtleneck: { UPPERBODY_Shirt: 'shop' },
  };
  const STORES = {
    'halcyon-optics': ['amber', 'polo', ['glasses-round']],
    'kumo-tea': ['yue', 'turtleneck'],
    'sora-ceramics': ['echo', 'apron'],
    'powderline': ['teo', 'hoodie'],
    'tidewater': ['luca', 'raglan'],
    'maison-cacao': ['marc', 'apron', ['glasses-half']],
    'liora': ['carmen', 'blazer', ['studs-gold']],
    'grindline': ['yusuke', 'hoodie', ['hoop-and-stud']],
    'kettle-and-crow': ['teo', 'apron'],
    'northpeak': ['omar', 'polo'],
    'saltline': ['echo', 'hoodie', ['headphones-neck']],
    'ridgeline-supply': ['kiran', 'bomber', ['studs-gold']],
    'nest-and-nook': ['luca', 'cardigan'],
    'atelier-noor': ['leila', 'polo', ['hoops-gold']],
    'little-timber': ['will', 'raglan', ['stud-one']],
    'inkwell': ['zuri', 'cardigan', ['hoops-gold']],
    'leaf-and-loam': ['yue', 'apron'],
    'spokehaus': ['victor', 'bomber', ['studs-silver']],
    'juniper-linen': ['amber', 'raglan'],
    'tonewood': ['marc', 'turtleneck', ['glasses-half']],
    'fetch-and-fern': ['kiran', 'polo', ['studs-gold']],
    'petal-and-post': ['yusuke', 'apron', ['hoop-and-stud']],
    'copperleaf': ['matt', 'apron'],
  };
  window.__gen2 = (S) => {
    const [id, clothes, accessories = []] = STORES[S.slug];
    const colors = {};
    Object.entries(PARTS[clothes]).forEach(([mesh, c]) => { colors[mesh] = c === 'shop' ? S.primary : c; });
    return {
      avatarModelUrl: `${MODELS}${id}.glb?v=1`,
      avatarMeshColors: { UPPERBODY_Top: S.primary, HEAD_Hat: S.primary, LOWERBODY_Pants: '#1F2A37',
        ...(id === 'victor' ? { HEAD_Hair: '#EFE3C8' } : {}), ...colors },
      clothes, accessories, restingMouth: 'closed', avatarQuality: 'high',
    };
  };
})();
