// Preserve identical cluster positions, sizes and colors at both LODs.
export const crownClusters=Object.freeze([[0,.02,0],[.38,.12,0],[-.38,.04,0],[0,.12,.38],[0,.04,-.38],[.13,.38,.12],[-.12,-.28,.05]].map(Object.freeze));
export function chooseTreeLOD(distance,previous){return distance<(previous===true?135:previous===false?95:115)}
export function layerVisibility(groups,enabled){const hidden=new Set(),all=new Set();for(const [k,ids] of Object.entries(groups)){for(const id of ids){all.add(id);if(!enabled.has(k))hidden.add(id)}}return new Map([...all].map(id=>[id,!hidden.has(id)]))}
