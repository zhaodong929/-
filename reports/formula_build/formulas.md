$$R=\{(u,c)\mid u\in U,\ c\in C,\ r_{uc}=1\}\qquad\text{(2-1)}$$

$$\operatorname{TopK}(u)=\operatorname{argsort}_{c\in C\setminus C_u^{\mathrm{train}}}s(u,c)\qquad\text{(2-2)}$$

$$e_i^{(k+1)}=\sum_{j\in\mathcal{N}(i)}\frac{1}{\sqrt{|\mathcal{N}(i)|\,|\mathcal{N}(j)|}}e_j^{(k)}\qquad\text{(2-3)}$$

$$s_{\mathrm{graph}}(u,c)=z_u^{\top}z_c\qquad\text{(2-4)}$$

$$e_c=\operatorname{Encoder}(x_c),\quad e_u=\operatorname{Encoder}(p_u)\qquad\text{(2-5)}$$

$$s_{\mathrm{sem}}(u,c)=\cos(e_u,e_c)=\frac{e_u\cdot e_c}{\|e_u\|\,\|e_c\|}\qquad\text{(2-6)}$$

$$KG=(V,E,R),\quad V=U\cup C\cup K\cup A\qquad\text{(2-7)}$$

$$s_{\mathrm{prereq}}(u,c)=\frac{|K_u^{\mathrm{hist}}\cap \operatorname{Pre}(K_c)|}{|\operatorname{Pre}(K_c)|}\qquad\text{(2-8)}$$

$$L_{\mathrm{CL}}=-\log\frac{\exp(\operatorname{sim}(h_c,g_c)/\tau)}{\sum_{c'\in B}\exp(\operatorname{sim}(h_c,g_{c'})/\tau)}\qquad\text{(2-9)}$$

$$L_{\mathrm{KD}}=\operatorname{MSE}(s_{\mathrm{rerank}}(u,c),y_{\mathrm{teacher}}(u,c))\qquad\text{(2-10)}$$

$$\operatorname{base\_score}(u,c)=w_s\,s_{\mathrm{sem}}(u,c)+w_g\,s_{\mathrm{graph}}(u,c)+w_p\,s_{\mathrm{prereq}}(u,c)\qquad\text{(2-11)}$$

$$\operatorname{final\_score}(u,c)=\beta\,s_{\mathrm{rerank}}(u,c)+(1-\beta)\operatorname{base\_score}(u,c)\qquad\text{(2-12)}$$

$$f:(R,X,P,KG)\rightarrow\{\operatorname{TopK}(u)\mid u\in U\}\qquad\text{(3-1)}$$

$$s_{\mathrm{rerank}}(u,c)=\operatorname{MLP}([s_{\mathrm{sem}},s_{\mathrm{graph}},s_{\mathrm{prereq}},pop,overlap,diff,category])\qquad\text{(4-6)}$$

$$\operatorname{base\_score}(u,c)=w_s\,\operatorname{semantic\_score}(u,c)+w_g\,\operatorname{graph\_score}(u,c)+w_p\,\operatorname{prerequisite\_score}(u,c)\qquad\text{(4-8)}$$

$$\operatorname{final\_score}(u,c)=\beta\,s_{\mathrm{rerank}}(u,c)+(1-\beta)\operatorname{base\_score}(u,c)\qquad\text{(4-9)}$$
