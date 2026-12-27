// Infinity Photos vision adapter (Kris wire #6: OpenCLIP + SAM2)
// Phone-local first, offline by default. Engines injected only when Kris enables.
// No network, no model download, no secrets, vendors nothing.
export function createVisionAdapter({clip=null,sam=null,ownerId="owner"}={}){
  const queue=[];
  return {
    ownerId,
    status(){return {clip:!!clip,sam:!!sam,offline:!clip&&!sam,queued:queue.length};},
    async label(image){
      if(!image?.id) return {ok:false,reason:"image_id_required"};
      if(!clip) {queue.push({kind:"label",id:image.id}); return {ok:false,reason:"clip_not_enabled_queued",queued:true};}
      const labels=await clip(image);
      return {ok:true,labels:Array.isArray(labels)?labels:[],private:true};
    },
    async segment(image){
      if(!image?.id) return {ok:false,reason:"image_id_required"};
      if(!sam) {queue.push({kind:"segment",id:image.id}); return {ok:false,reason:"sam_not_enabled_queued",queued:true};}
      const masks=await sam(image);
      return {ok:true,masks:Array.isArray(masks)?masks:[],private:true};
    },
    drain(){const out=queue.splice(0);return out;}
  };
}
