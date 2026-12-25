function masirActions(root,M){
  root.querySelectorAll('li[data-r]').forEach(function(li){
    var k=li.dataset.k,m=M[k],ic={go:'external-link',wait:'scale',act:'checks'}[k],t=li.dataset.t||li.querySelector('.h').textContent.replace(/[\u2066\u2069]/g,'');
    var box=document.createElement('span');box.className='acts';
    [['here','message-2',m[0],m[1]],['go',ic,m[2],m[3]]].forEach(function(a){
      var b=document.createElement('button');b.type='button';b.className='ib '+a[0];b.title=a[2];
      b.setAttribute('aria-label',a[2]+': '+t);b.innerHTML='<i class="ti ti-'+a[1]+'" aria-hidden="true"></i>';
      b.onclick=function(){sendPrompt(a[3].replace('{r}',M.p+' — '+li.dataset.r)+': '+t)};
      box.appendChild(b)});
    li.appendChild(box)})
}
