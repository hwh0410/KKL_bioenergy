// Keep the existing aspect ratio; cap pixel count to avoid exhausting GPU memory.
export function captureDimensions(width,height,longEdge=2560,maxDimension=4096,maxPixels=8500000){
 if(!Number.isFinite(width)||!Number.isFinite(height)||width<=0||height<=0)throw Error('無效畫面尺寸');
 if(!Number.isFinite(longEdge)||longEdge<=0||!Number.isFinite(maxDimension)||maxDimension<1)throw Error('無效輸出解析度');
 const scale=Math.min(longEdge/Math.max(width,height),maxDimension/Math.max(width,height),Math.sqrt(maxPixels/(width*height)));
 return {width:Math.max(1,Math.floor(width*scale)),height:Math.max(1,Math.floor(height*scale))}
}
export function fitDistance(radius,fov,aspect){
 const halfVertical=fov*Math.PI/360,halfHorizontal=Math.atan(Math.tan(halfVertical)*Math.max(.1,aspect));
 return radius/Math.sin(Math.min(halfVertical,halfHorizontal))*1.08
}
