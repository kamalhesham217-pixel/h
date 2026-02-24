# main.py
import os
import cv2
import numpy as np
import mediapipe as mp
import json
import uuid
from datetime import datetime
from fastapi import FastAPI, File, UploadFile, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import uvicorn
from pathlib import Path
import threading
import time

app = FastAPI(
    title="تنس فريدوم - النسخة المتكاملة",
    description="تحليل مباريات التنس",
    version="5.1.1 - progress bar يتحدث تدريجياً"
)

BASE_DIR = Path(__file__).parent
TEMPLATES_DIR = BASE_DIR / "templates"
UPLOAD_DIR = BASE_DIR / "uploads"
REPORTS_DIR = BASE_DIR / "reports"
STATIC_DIR = BASE_DIR / "static"

for directory in [TEMPLATES_DIR, UPLOAD_DIR, REPORTS_DIR, STATIC_DIR]:
    directory.mkdir(exist_ok=True)

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# ────────────────────────────────────────────
#               صفحة HTML الكاملة (التصميم الأصلي)
# ────────────────────────────────────────────

INDEX_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>تنس فريدوم · تحليل الأداء بالذكاء الاصطناعي</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css">
    <style>
        *{margin:0;padding:0;box-sizing:border-box}html{scroll-behavior:smooth}body{font-family:"Tajawal",system-ui,sans-serif;color:#fff;min-height:100vh;line-height:1.7;direction:rtl;overflow-x:hidden;display:flex;flex-direction:column}.bg-slideshow{position:fixed;inset:0;z-index:-1;overflow:hidden}.bg-slideshow::after{content:'';position:absolute;inset:0;background:linear-gradient(rgba(0,0,0,.65),rgba(0,20,8,.85));z-index:2}.bg-layer{position:absolute;inset:0;background-size:cover;background-position:center;background-repeat:no-repeat;z-index:1;transform:translateX(0%);transition:none}.bg-layer.slide-out-right{transition:transform 1.1s cubic-bezier(.76,0,.24,1);transform:translateX(100%)}.bg-layer.slide-in-from-left{transform:translateX(-100%)}.bg-layer.slide-in-active{transition:transform 1.1s cubic-bezier(.76,0,.24,1);transform:translateX(0%)}.hero{height:100vh;width:100%;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:1.5rem;position:relative;overflow:hidden}h1{font-size:clamp(2.8rem,9vw,5rem);font-weight:800;letter-spacing:-.01em;margin-bottom:1.5rem;background:linear-gradient(135deg,#b5ffb5,#6effe8);-webkit-background-clip:text;background-clip:text;color:transparent;text-shadow:0 0 40px rgba(0,255,150,.3);line-height:1.3}.hero p{font-size:1.35rem;font-weight:350;color:#e0f0e5;max-width:750px;margin-bottom:3rem;text-shadow:0 2px 12px rgba(0,0,0,.6);line-height:1.8}.start-btn{background:transparent;border:3px solid #20e09f;color:#d0ffd0;padding:1.2rem 4rem;border-radius:100px;font-size:1.5rem;font-weight:700;cursor:pointer;transition:.25s ease;animation:softBounce 2.5s infinite;box-shadow:0 0 30px #20e09f60;backdrop-filter:blur(4px);font-family:"Tajawal",sans-serif}.start-btn:hover{background:#20e09f;color:#0a2a1a;transform:scale(1.06) translateY(-5px);box-shadow:0 25px 30px -10px #75ffb0}@keyframes softBounce{0%,100%{transform:translateY(0)}50%{transform:translateY(10px)}}.upload-section{min-height:100vh;display:flex;justify-content:center;align-items:center;padding:3rem 1.5rem;background:rgba(0,0,0,.25)}.upload-box{background:rgba(20,40,28,.45);backdrop-filter:blur(15px);-webkit-backdrop-filter:blur(15px);border:2px dashed #3fba7d;border-radius:4rem;padding:5rem 4rem;text-align:center;max-width:800px;width:100%;transition:.2s;box-shadow:0 40px 60px -20px #000c}.upload-box:hover{border-color:#b0ffb0;background:rgba(20,55,35,.6)}.upload-icon{font-size:6rem;color:#a0ffb0;margin-bottom:1.2rem;filter:drop-shadow(0 10px 15px #1ddf75)}.upload-box h2{font-size:2.8rem;font-weight:700;margin-bottom:.8rem;color:#f0fff0}.upload-box p{font-size:1.25rem;color:#cdeddb;margin-bottom:2.5rem;line-height:1.7}.btn-upload{background:#00ee99;color:#022013;padding:1.2rem 3.5rem;border:none;border-radius:60px;font-size:1.4rem;font-weight:700;cursor:pointer;transition:.2s;box-shadow:0 8px 26px #00dba280;border:1px solid #9effc0;font-family:"Tajawal",sans-serif;display:inline-flex;align-items:center;gap:.6rem}.btn-upload:hover{background:#7affd0;transform:scale(1.05);box-shadow:0 15px 35px -5px #00ffbb}#fileInput{display:none}.file-name{margin-top:1.5rem;font-size:1.1rem;background:#0a322070;padding:.6rem 1.8rem;border-radius:40px;display:inline-block;border:1px solid #00dba2;font-family:"Tajawal",sans-serif}.analysis-panel{width:100%;max-width:1400px;margin:0 auto 6rem;padding:0 1.5rem;display:none;flex:1}.video-card{background:rgba(0,30,15,.4);backdrop-filter:blur(14px);border-radius:4rem;padding:2.5rem;border:1px solid #50e0a0;margin-bottom:0;box-shadow:0 30px 40px -20px #000;width:100%}.video-wrapper{display:flex;flex-direction:column;gap:2rem;align-items:center;width:100%}.video-container{position:relative;width:100%;border-radius:3rem;overflow:hidden;border:3px solid #50f0a0;background:#0a2a1a;min-height:300px;display:flex;align-items:center;justify-content:center}video{width:100%;max-height:500px;display:block;background:#051505}.delete-btn{position:absolute;top:20px;left:20px;background:rgba(220,38,38,.9);color:#fff;border:none;width:45px;height:45px;border-radius:50%;display:flex;align-items:center;justify-content:center;cursor:pointer;font-size:1.2rem;transition:all .3s;box-shadow:0 4px 10px rgba(0,0,0,.5);z-index:10}.delete-btn:hover{background:#ef4444;transform:scale(1.1) rotate(90deg)}.ad-space{width:100%;height:100%;min-height:500px;display:none;align-items:center;justify-content:center;background:linear-gradient(135deg,#0d2a1a,#1a3a2a);color:#a0ffb0;text-align:center;padding:3rem;border-radius:2rem;border:3px solid #50f0a0;font-size:2.2rem;font-weight:700;box-shadow:inset 0 0 50px rgba(0,255,150,.3),0 15px 40px rgba(0,0,0,.5);flex-direction:column;gap:1.5rem}.analyze-btn{background:#b0ffb0;border:none;color:#022013;font-weight:600;font-size:1.6rem;padding:1rem 2.5rem;border-radius:50px;display:flex;align-items:center;justify-content:center;gap:.8rem;box-shadow:0 8px 20px -8px #3ff0b0;transition:all .25s;cursor:pointer;border:1px solid rgba(255,255,255,.3);font-family:"Tajawal",sans-serif;width:100%;max-width:650px;letter-spacing:.5px}.analyze-btn i{font-size:1.8rem}.analyze-btn:hover:not(:disabled){background:#d0ffd0;transform:translateY(-2px);box-shadow:0 12px 25px -8px #3ff0b0}.analyze-btn:disabled{opacity:.5;filter:grayscale(.6);cursor:not-allowed}.progress-container{width:100%;background-color:#1a3a2a;border-radius:25px;margin-top:2rem;margin-bottom:3rem;overflow:hidden;border:2px solid #60f0b0;box-shadow:0 10px 30px rgba(0,0,0,.5)}.progress-bar{height:30px;width:0;background:linear-gradient(90deg,#20e09f,#6effe8);border-radius:25px;text-align:center;line-height:30px;color:#022013;font-weight:700;font-size:14px;transition:width .4s;box-shadow:0 0 20px #20e09f;white-space:nowrap;overflow:hidden;padding:0 10px}.master-card{background:rgba(15,35,25,.7);backdrop-filter:blur(16px);border-radius:4rem;padding:2.8rem;border:1px solid #60f0b0;box-shadow:0 30px 45px -12px #000;margin-top:3rem}.master-title{display:flex;align-items:center;gap:1rem;font-size:2.3rem;font-weight:700;color:#e0ffe0;border-bottom:3px solid #60f0b0;padding-bottom:1.2rem;margin-bottom:2rem;flex-direction:row-reverse}.master-title i{color:#a0ffa0;font-size:2.8rem}.grid-4cards{display:grid;grid-template-columns:repeat(2,1fr);gap:1.8rem;margin-bottom:2.5rem}.card{background:rgba(0,35,20,.6);backdrop-filter:blur(8px);border-radius:2.5rem;padding:1.8rem;border:1px solid #40d090;min-height:280px;display:flex;flex-direction:column;transition:all .3s}.card:hover{border-color:#a0ffb0;background:rgba(0,50,25,.7);transform:translateY(-3px)}.card h3{display:flex;align-items:center;gap:.7rem;font-size:1.6rem;font-weight:700;color:#e0ffe0;margin-bottom:1.2rem;border-bottom:2px solid #60f0b0;padding-bottom:.6rem;flex-direction:row-reverse}.card h3 i{color:#80ffb0;font-size:1.8rem}.card-content{flex:1;display:flex;flex-direction:column;gap:.9rem;overflow-y:auto}.card-item{background:#0d301db0;border-radius:1.8rem;padding:.9rem 1.3rem;font-size:.95rem;border:1px solid #60dda0;display:flex;align-items:center;gap:.8rem;flex-direction:row-reverse;text-align:right}.card-item i{font-size:1.2rem}.strength-icon{color:#a0ffa0}.weakness-icon{color:#ffb08a}.dev-icon{color:#f5e56b}.tool-icon{color:#6ee7ff}.skills-full{background:rgba(0,45,25,.7);border-radius:2.5rem;padding:2rem;border:1px solid #30d090;margin-bottom:2rem}.skills-full h3{display:flex;align-items:center;gap:.8rem;font-size:1.9rem;font-weight:700;margin-bottom:1.5rem;color:#dcffdc;flex-direction:row-reverse}.skills-full h3 i{color:#ffe074}.skills-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1.2rem}.skill-card{background:#194b30b0;border-radius:2rem;padding:1.2rem 1.5rem;border:1px solid #60f0a0;text-align:right}.skill-card i{color:#fedb7b;margin-left:.5rem}.overall-footer{background:linear-gradient(120deg,#174d2e,#1b5e3b);border-radius:3rem;padding:1.8rem 2.5rem;display:flex;align-items:center;gap:2rem;font-size:1.25rem;border:1px solid #90ffc0;flex-direction:row-reverse;text-align:right}.overall-footer i{font-size:2.5rem;color:#fcd770}.player-stats{display:flex;justify-content:space-around;flex-wrap:wrap;gap:1.5rem;width:100%}.player-stat{text-align:center;background:rgba(0,0,0,.3);padding:.8rem 1.5rem;border-radius:2rem;border:1px solid #60f0b0;min-width:140px}.player-stat .player-name{font-weight:700;color:#b0ffb0;font-size:1.2rem}.player-stat .player-score{font-size:2rem;font-weight:800;color:#ffe484;line-height:1.2}.player-stat .winner-badge{background:#ffd966;color:#0a2a1a;padding:.3rem 1rem;border-radius:2rem;font-weight:700;margin-top:.4rem;display:inline-block}.spinner{display:inline-block;width:28px;height:28px;border:4px solid #306040;border-radius:50%;border-top-color:#a0ffb0;animation:spin 1s linear infinite;margin-left:12px}@keyframes spin{to{transform:rotate(360deg)}}.site-footer{background:rgba(10,30,18,.85);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-top:2px solid #20e09f;padding:3rem 1.5rem 2rem;margin-top:4rem;width:100%}.footer-container{max-width:1200px;margin:0 auto}.footer-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:1.5rem;margin-bottom:2rem}.footer-box{background:rgba(15,35,25,.7);backdrop-filter:blur(8px);border:1px solid #20e09f60;border-radius:2rem;padding:1.8rem 1rem;text-align:center;transition:all .3s;cursor:pointer;text-decoration:none;color:#fff;display:flex;flex-direction:column;align-items:center;gap:.8rem;box-shadow:0 10px 20px -10px #0008}.footer-box:hover{border-color:#a0ffb0;background:rgba(20,60,35,.8);transform:translateY(-5px);box-shadow:0 15px 30px -10px #20e09f}.footer-box i{font-size:2.5rem;color:#a0ffb0;filter:drop-shadow(0 0 10px #20e09f80)}.footer-box span{font-size:1.2rem;font-weight:700}.footer-box small{font-size:.9rem;color:#cdeddb}.footer-copyright{text-align:center;margin-top:1rem;padding-top:1.5rem;border-top:1px solid #20e09f33;color:#a0f0b0;font-size:.9rem}@media (max-width:800px){.grid-4cards{grid-template-columns:1fr}.footer-grid{grid-template-columns:repeat(2,1fr)}.delete-btn{top:10px;left:10px;width:35px;height:35px;font-size:1rem}}@media (max-width:500px){.footer-grid{grid-template-columns:1fr}}
    </style>
</head>
<body>
    <div class="bg-slideshow" id="bgSlideshow"></div>

    <section class="hero">
        <h1>أطلق العنان لإمكاناتك<br>حلّل لعبتك باحترافية</h1>
        <p>كل ضربة تحكي قصة. اكتشف نقاط قوتك الخفية، أصلح نقاط ضعفك، وتدرب مثل المحترفين مع رؤى مدعومة بالذكاء الاصطناعي.</p>
        <button class="start-btn" id="startBtn">▶ ابدأ رحلتك</button>
    </section>

    <section class="upload-section" id="upload" style="display:none;">
        <div class="upload-box">
            <div class="upload-icon">🎾</div>
            <h2>ارفع فيديو مباراتك</h2>
            <p>دع الذكاء الاصطناعي يحلّل كل التفاصيل — الإرسال، حركة القدمين، الضربات، والاستراتيجية</p>
            <button class="btn-upload" onclick="document.getElementById('fileInput').click()">
                <i class="fas fa-cloud-upload-alt"></i> اختر فيديو
            </button>
            <input type="file" id="fileInput" accept="video/*">
            <div id="fileNameDisplay" class="file-name" style="display:none;"></div>
        </div>
    </section>

    <div class="analysis-panel" id="analysisPanel">
        <div class="video-card">
            <div class="video-wrapper">
                <div class="video-container">
                    <video id="videoPlayer" controls style="display:block;"></video>
                    <div id="adSpace" class="ad-space">
                        <i class="fas fa-ad" style="font-size:4rem;color:#ffd966;"></i>
                        <p style="color:#a0ffb0;margin:0;">إعلان Google AdSense</p>
                        <p style="color:#80ffb0;font-size:1.6rem;margin:.5rem 0 0;">جاري تحليل الفيديو...</p>
                    </div>
                    <button class="delete-btn" id="deleteBtn" title="حذف الفيديو">
                        <i class="fas fa-trash-alt"></i>
                    </button>
                </div>
                
                <button class="analyze-btn" id="analyzeBtn" disabled>
                    <i class="fas fa-microchip"></i> حلّل الفيديو الآن
                </button>
            </div>
        </div>
        
        <div class="progress-container" id="progressContainer" style="display:none;">
            <div class="progress-bar" id="progressBar">0%</div>
        </div>

        <div id="masterReport" style="display:none;">
            <div class="master-card">
                <div class="master-title">
                    <i class="fas fa-clipboard-check"></i>
                    <span>تقرير الأداء الشامل 360°</span>
                </div>
                <div class="grid-4cards">
                    <div class="card"><h3><i class="fas fa-trophy"></i> نقاط القوة</h3><div class="card-content" id="strengthsList"></div></div>
                    <div class="card"><h3><i class="fas fa-exclamation-triangle"></i> نقاط الضعف</h3><div class="card-content" id="weaknessesList"></div></div>
                    <div class="card"><h3><i class="fas fa-arrow-up"></i> تطوير نقاط القوة</h3><div class="card-content" id="strengthsDevList"></div></div>
                    <div class="card"><h3><i class="fas fa-tools"></i> تحسين نقاط الضعف</h3><div class="card-content" id="weaknessesDevList"></div></div>
                </div>
                <div class="skills-full">
                    <h3><i class="fas fa-dumbbell"></i> المهارات للتدريب وكيفية تحسينها</h3>
                    <div class="skills-grid" id="skillsContainer"></div>
                </div>
                <div class="overall-footer">
                    <i class="fas fa-chart-line"></i>
                    <div class="player-stats" id="playerStats"></div>
                </div>
            </div>
        </div>
    </div>

    <footer class="site-footer">
        <div class="footer-container">
            <div class="footer-grid">
                <a href="/privacy" class="footer-box"><i class="fas fa-lock"></i><span>سياسة الخصوصية</span><small>بياناتك آمنة معنا</small></a>
                <a href="/terms" class="footer-box"><i class="fas fa-file-contract"></i><span>شروط الاستخدام</span><small>القواعد والحقوق</small></a>
                <a href="/about" class="footer-box"><i class="fas fa-users"></i><span>من نحن واتصل بنا</span><small>تعرف علينا وتواصل</small></a>
                <a href="/faq" class="footer-box"><i class="fas fa-question-circle"></i><span>الأسئلة الشائعة</span><small>إجابات لكل استفسار</small></a>
            </div>
            <div class="footer-copyright">
                <p>© 2025 تنس فريدوم - جميع الحقوق محفوظة. تحليل الأداء بتقنية الذكاء الاصطناعي.</p>
            </div>
        </div>
    </footer>

    <script>
        (function(){
            const slideshow=document.getElementById("bgSlideshow");
            const images=["1.jpg","2.jpg","3.jpg"];
            let currentIdx=0;
            let isAnimating=false;
            const layerA=document.createElement("div");
            const layerB=document.createElement("div");
            layerA.className="bg-layer";
            layerB.className="bg-layer";
            slideshow.appendChild(layerA);
            slideshow.appendChild(layerB);
            let activeLayer=layerA;
            let inactiveLayer=layerB;
            activeLayer.style.backgroundImage=`url('${images[0]}')`;

            function nextSlide(){
                if(isAnimating)return;
                isAnimating=true;
                const nextIdx=(currentIdx+1)%images.length;
                inactiveLayer.style.backgroundImage=`url('${images[nextIdx]}')`;
                inactiveLayer.style.zIndex="0";
                inactiveLayer.classList.remove("slide-out-right","slide-in-from-left","slide-in-active");
                inactiveLayer.classList.add("slide-in-from-left");
                activeLayer.style.zIndex="1";
                requestAnimationFrame(()=>{
                    requestAnimationFrame(()=>{
                        activeLayer.classList.add("slide-out-right");
                        inactiveLayer.classList.remove("slide-in-from-left");
                        inactiveLayer.classList.add("slide-in-active");
                        setTimeout(()=>{
                            activeLayer.classList.remove("slide-out-right");
                            activeLayer.style.zIndex="0";
                            inactiveLayer.classList.remove("slide-in-active");
                            inactiveLayer.style.zIndex="1";
                            [activeLayer,inactiveLayer]=[inactiveLayer,activeLayer];
                            currentIdx=nextIdx;
                            isAnimating=false;
                        },1150)
                    })
                })
            }
            setInterval(nextSlide,8000);

            const startBtn=document.getElementById("startBtn");
            const uploadSection=document.getElementById("upload");
            const fileInput=document.getElementById("fileInput");
            const fileNameDiv=document.getElementById("fileNameDisplay");
            const analysisPanel=document.getElementById("analysisPanel");
            const videoPlayer=document.getElementById("videoPlayer");
            const adSpace=document.getElementById("adSpace");
            const analyzeBtn=document.getElementById("analyzeBtn");
            const deleteBtn=document.getElementById("deleteBtn");
            const masterReport=document.getElementById("masterReport");
            const strengthsDiv=document.getElementById("strengthsList");
            const weaknessesDiv=document.getElementById("weaknessesList");
            const strengthsDevDiv=document.getElementById("strengthsDevList");
            const weaknessesDevDiv=document.getElementById("weaknessesDevList");
            const skillsContainer=document.getElementById("skillsContainer");
            const playerStatsDiv=document.getElementById("playerStats");
            const progressContainer=document.getElementById("progressContainer");
            const progressBar=document.getElementById("progressBar");

            let currentVideoId=null;
            let currentVideoURL=null;
            let analysisInterval=null;

            startBtn.addEventListener("click",()=>{uploadSection.style.display="flex";uploadSection.scrollIntoView({behavior:"smooth",block:"start"})});

            fileInput.addEventListener("change",async e=>{
                const file=e.target.files[0];
                if(!file)return;
                fileNameDiv.style.display="inline-block";
                fileNameDiv.innerHTML='<i class="fas fa-spinner fa-spin"></i> جاري الرفع...';
                analysisPanel.style.display="block";
                const formData=new FormData();
                formData.append("video",file);
                try{
                    const response=await fetch("/api/upload",{method:"POST",body:formData});
                    if(!response.ok)throw new Error("فشل الرفع");
                    const data=await response.json();
                    currentVideoId=data.video_id;
                    fileNameDiv.innerHTML=`<i class="fas fa-check-circle" style="color:#00ffaa;"></i> ${data.filename}`;
                    if(currentVideoURL)URL.revokeObjectURL(currentVideoURL);
                    currentVideoURL=URL.createObjectURL(file);
                    videoPlayer.src=currentVideoURL;
                    videoPlayer.load();
                    analyzeBtn.disabled=false;
                    masterReport.style.display="none";
                    progressContainer.style.display="none";
                    videoPlayer.style.display="block";
                    adSpace.style.display="none";
                    analysisPanel.scrollIntoView({behavior:"smooth",block:"center"})
                }catch(error){
                    fileNameDiv.innerHTML='<i class="fas fa-exclamation-circle" style="color:#ff6666;"></i> فشل الرفع'
                }
            });

            deleteBtn.addEventListener("click",async()=>{
                if(currentVideoId){
                    try{await fetch(`/api/delete/${currentVideoId}`,{method:"DELETE"})}catch(error){console.error("خطأ في حذف الفيديو:",error)}
                }
                if(currentVideoURL)URL.revokeObjectURL(currentVideoURL);
                currentVideoURL=null;
                currentVideoId=null;
                if(analysisInterval)clearInterval(analysisInterval);
                fileInput.value="";
                fileNameDiv.style.display="none";
                videoPlayer.src="";
                videoPlayer.load();
                analyzeBtn.disabled=true;
                masterReport.style.display="none";
                progressContainer.style.display="none";
                videoPlayer.style.display="block";
                adSpace.style.display="none";
                analyzeBtn.innerHTML=`<i class="fas fa-microchip"></i> حلّل الفيديو الآن`;
                uploadSection.scrollIntoView({behavior:"smooth",block:"center"})
            });

            analyzeBtn.addEventListener("click",async()=>{
                if(!currentVideoId||!videoPlayer.src)return;
                analyzeBtn.disabled=true;
                analyzeBtn.innerHTML=`<span class="spinner"></span> جاري التحليل...`;
                masterReport.style.display="none";
                progressContainer.style.display="block";
                progressBar.style.width="0%";
                progressBar.textContent="0%";
                videoPlayer.style.display="none";
                adSpace.style.display="flex";
                try{
                    const response=await fetch(`/api/analyze/${currentVideoId}`,{method:"POST"});
                    if(!response.ok)throw new Error("فشل بدء التحليل");
                    let progress=0;
                    if(analysisInterval)clearInterval(analysisInterval);
                    analysisInterval=setInterval(async()=>{
                        try{
                            const progressResponse=await fetch(`/api/progress/${currentVideoId}`);
                            if(progressResponse.ok){
                                const progressData=await progressResponse.json();
                                progress=progressData.progress;
                                progressBar.style.width=progress+"%";
                                progressBar.textContent=Math.floor(progress)+"%";
                                if(progress>=100){
                                    clearInterval(analysisInterval);
                                    analysisInterval=null;
                                    const reportResponse=await fetch(`/api/report/${currentVideoId}`);
                                    if(reportResponse.ok){
                                        const report=await reportResponse.json();
                                        setTimeout(()=>{
                                            progressContainer.style.display="none";
                                            videoPlayer.style.display="block";
                                            adSpace.style.display="none";
                                            if(report.error){alert(report.message)}
                                            else{
                                                updateReportUI(report);
                                                masterReport.style.display="block";
                                                masterReport.scrollIntoView({behavior:"smooth",block:"start"})
                                            }
                                            analyzeBtn.innerHTML=`<i class="fas fa-microchip"></i> حلّل الفيديو الآن`;
                                            analyzeBtn.disabled=false;
                                        },500)
                                    }
                                }
                            }
                        }catch(error){console.error("خطأ في جلب التقدم:",error)}
                    },500)
                }catch(error){
                    console.error("خطأ في التحليل:",error);
                    alert("فشل التحليل. يرجى المحاولة مرة أخرى.");
                    progressContainer.style.display="none";
                    videoPlayer.style.display="block";
                    adSpace.style.display="none";
                    analyzeBtn.innerHTML=`<i class="fas fa-microchip"></i> حلّل الفيديو الآن`;
                    analyzeBtn.disabled=false;
                }
            });

            function updateReportUI(report){
                strengthsDiv.innerHTML="";
                report.strengths.forEach(s=>{strengthsDiv.innerHTML+=`<div class="card-item"><i class="fas fa-bolt strength-icon"></i> ${s}</div>`});
                weaknessesDiv.innerHTML="";
                report.weaknesses.forEach(w=>{weaknessesDiv.innerHTML+=`<div class="card-item"><i class="fas fa-exclamation-triangle weakness-icon"></i> ${w}</div>`});
                strengthsDevDiv.innerHTML="";
                report.strengths_development.forEach(d=>{strengthsDevDiv.innerHTML+=`<div class="card-item"><i class="fas fa-lightbulb dev-icon"></i> ${d}</div>`});
                weaknessesDevDiv.innerHTML="";
                report.weaknesses_improvement.forEach(d=>{weaknessesDevDiv.innerHTML+=`<div class="card-item"><i class="fas fa-wrench tool-icon"></i> ${d}</div>`});
                skillsContainer.innerHTML="";
                report.skills.forEach(s=>{skillsContainer.innerHTML+=`<div class="skill-card"><i class="fas fa-bullseye"></i> <strong>${s.name}:</strong> ${s.tip}</div>`});
                const winner=report.player1_score>=report.player2_score?1:2;
                playerStatsDiv.innerHTML=`
                    <div class="player-stat">
                        <div class="player-name">اللاعب 1</div>
                        <div class="player-score">${report.player1_score}%</div>
                        ${winner===1?'<div class="winner-badge">🏆 الفائز</div>':''}
                    </div>
                    <div class="player-stat">
                        <div class="player-name">اللاعب 2</div>
                        <div class="player-score">${report.player2_score}%</div>
                        ${winner===2?'<div class="winner-badge">🏆 الفائز</div>':''}
                    </div>
                `
            }

            window.addEventListener("beforeunload",()=>{
                if(currentVideoURL)URL.revokeObjectURL(currentVideoURL);
                if(analysisInterval)clearInterval(analysisInterval)
            })
        })();
    </script>
</body>
</html>"""

with open(TEMPLATES_DIR / "index.html", "w", encoding="utf-8") as f:
    f.write(INDEX_HTML)

# ────────────────────────────────────────────
#               MediaPipe Setup
# ────────────────────────────────────────────

mp_pose = mp.solutions.pose
pose = mp_pose.Pose(
    static_image_mode=False,
    model_complexity=1,
    min_detection_confidence=0.55,
    min_tracking_confidence=0.55
)

analysis_progress = {}

# ────────────────────────────────────────────
#               Analyzer مع تحديث تقدم حقيقي
# ────────────────────────────────────────────

class TennisMatchAnalyzer:
    def __init__(self):
        self.GREEN_LOWER = np.array([35, 40, 40])
        self.GREEN_UPPER = np.array([85, 255, 255])
        self.BALL_LOWER  = np.array([20, 80, 150])
        self.BALL_UPPER  = np.array([40, 255, 255])

    def detect_court_green(self, frame):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.GREEN_LOWER, self.GREEN_UPPER)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5,5), np.uint8))
        return np.sum(mask > 0) / mask.size

    def detect_players(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = pose.process(rgb)
        if not results.pose_landmarks:
            return False, 0.0
        vis = [lm.visibility for lm in results.pose_landmarks.landmark]
        avg_vis = np.mean(vis)
        return avg_vis > 0.45, avg_vis

    def detect_ball(self, frame):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.BALL_LOWER, self.BALL_UPPER)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3,3), np.uint8))
        cnt = cv2.countNonZero(mask)
        return 25 < cnt < 1200

    def analyze_video(self, video_path: str, video_id: str) -> dict:
        analysis_progress[video_id] = 5

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            analysis_progress[video_id] = 100
            return {"error": True, "message": "لا يمكن فتح الفيديو"}

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames < 100:
            cap.release()
            analysis_progress[video_id] = 100
            return {"error": True, "message": "الفيديو قصير جدًا"}

        # حد أقصى للتحليل (مثلاً أول 5 دقايق)
        max_check_sec = 300
        max_frames_check = min(total_frames, int(fps * max_check_sec))

        step = max(4, int(fps * 0.5))  # كل ~0.5 ثانية
        analyzed = 0
        green_sum = 0.0
        player_count = 0
        player_conf_sum = 0.0
        ball_count = 0
        rally_starts = []
        rally_active = False
        last_ball = -9999

        frame_idx = 0
        last_progress_update = time.time()

        while cap.isOpened() and frame_idx < max_frames_check:
            ret, frame = cap.read()
            if not ret: break
            frame_idx += 1

            if frame_idx % step != 0:
                continue

            analyzed += 1

            # تحديث الـ progress كل 0.4 ثانية تقريباً أو كل 20 إطار
            current_time = time.time()
            if current_time - last_progress_update > 0.4 or analyzed % 20 == 0:
                progress = 5 + int(90 * (frame_idx / max_frames_check))
                analysis_progress[video_id] = min(98, progress)
                last_progress_update = current_time

            green = self.detect_court_green(frame)
            green_sum += green

            has_p, conf = self.detect_players(frame)
            if has_p:
                player_count += 1
                player_conf_sum += conf

            has_b = self.detect_ball(frame)
            if has_b:
                ball_count += 1
                if not rally_active:
                    rally_active = True
                    rally_starts.append(frame_idx)
                last_ball = frame_idx
            elif rally_active and (frame_idx - last_ball > fps * 1.5):
                rally_active = False

        cap.release()

        # إنهاء التحليل
        analysis_progress[video_id] = 100

        if analyzed == 0:
            return {"error": True, "message": "لم يتم قراءة أي إطار"}

        avg_green = green_sum / analyzed
        player_ratio = player_count / analyzed
        avg_conf = player_conf_sum / player_count if player_count > 0 else 0
        ball_ratio = ball_count / analyzed

        long_rallies = 0
        rally_lengths = []
        for i in range(1, len(rally_starts)):
            length_f = rally_starts[i] - rally_starts[i-1]
            length_sec = length_f / fps
            rally_lengths.append(length_sec)
            if length_sec >= 3.0:
                long_rallies += 1

        avg_rally = np.mean(rally_lengths) if rally_lengths else 0

        score = 0
        if avg_green >= 0.22: score += 30
        elif avg_green >= 0.18: score += 22
        elif avg_green >= 0.14: score += 14

        if player_ratio >= 0.45: score += 35
        elif player_ratio >= 0.38: score += 25
        elif player_ratio >= 0.30: score += 15

        if avg_conf >= 0.50: score += 15
        elif avg_conf >= 0.45: score += 10

        if ball_ratio >= 0.12: score += 25
        elif ball_ratio >= 0.08: score += 15

        if long_rallies >= 6: score += 25
        elif long_rallies >= 4: score += 18
        elif long_rallies >= 2: score += 10

        if avg_rally >= 4.0: score += 15
        elif avg_rally >= 3.0: score += 10

        is_valid = score >= 80

        if not is_valid:
            return {
                "error": True,
                "message": "الفيديو لا يبدو مباراة تنس كاملة",
                "reason": f"نقاط: {score}/135 | أخضر: {avg_green:.1%} | لاعبين: {player_ratio:.1%} (ثقة {avg_conf:.1%}) | كرة: {ball_ratio:.1%} | تبادلات طويلة: {long_rallies} | متوسط rally: {avg_rally:.1f} ث",
                "details": {
                    "avg_green": f"{avg_green:.1%}",
                    "player_ratio": f"{player_ratio:.1%}",
                    "avg_confidence": f"{avg_conf:.1%}",
                    "ball_ratio": f"{ball_ratio:.1%}",
                    "long_rallies": long_rallies,
                    "avg_rally_sec": round(avg_rally, 1),
                    "analyzed_frames": analyzed,
                    "total_duration_sec": round(total_frames / fps, 1)
                }
            }

        return {
            "error": False,
            "message": "تم التعرف على مباراة تنس",
            "reason": f"نقاط: {score}/135 | تبادلات طويلة: {long_rallies} | متوسط طول التبادل: {avg_rally:.1f} ثانية",
            "details": {
                "avg_green": f"{avg_green:.1%}",
                "player_ratio": f"{player_ratio:.1%}",
                "avg_confidence": f"{avg_conf:.1%}",
                "ball_ratio": f"{ball_ratio:.1%}",
                "long_rallies": long_rallies,
                "avg_rally_sec": round(avg_rally, 1),
                "analyzed_frames": analyzed,
                "total_duration_sec": round(total_frames / fps, 1)
            },
            "strengths": ["تغطية جيدة للملعب", "إرسال قوي", "تركيز عالي"],
            "weaknesses": ["بعض الأخطاء غير المجبرة", "الضربة الخلفية تحتاج تحسين"],
            "skills": [
                {"name": "الإرسال", "level": "جيد جداً"},
                {"name": "الضربة الأمامية", "level": "ممتاز"},
                {"name": "اللعب عند الشبكة", "level": "متوسط إلى جيد"}
            ],
            "player1_score": 83 + min(10, long_rallies),
            "player2_score": 72 + min(8, long_rallies // 2),
            "analysis_date": datetime.now().isoformat()
        }

analyzer = TennisMatchAnalyzer()

# ────────────────────────────────────────────
#                  Routes
# ────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/upload")
async def upload_video(video: UploadFile = File(...)):
    allowed = ('.mp4', '.mov', '.avi', '.mkv')
    if not video.filename.lower().endswith(allowed):
        raise HTTPException(400, "صيغة غير مدعومة")

    vid = str(uuid.uuid4())
    ext = Path(video.filename).suffix
    path = UPLOAD_DIR / f"{vid}{ext}"

    content = await video.read()
    with open(path, "wb") as f:
        f.write(content)

    return {"video_id": vid, "filename": video.filename}

@app.delete("/api/delete/{video_id}")
async def delete_video(video_id: str):
    for file in UPLOAD_DIR.glob(f"{video_id}.*"):
        try: file.unlink()
        except: pass

    report = REPORTS_DIR / f"{video_id}.json"
    if report.exists():
        try: report.unlink()
        except: pass

    analysis_progress.pop(video_id, None)
    return {"message": "تم الحذف بنجاح"}

@app.post("/api/analyze/{video_id}")
async def start_analyze(video_id: str):
    files = list(UPLOAD_DIR.glob(f"{video_id}.*"))
    if not files:
        raise HTTPException(404, "الفيديو غير موجود")

    def background_task():
        try:
            result = analyzer.analyze_video(str(files[0]), video_id)
            with open(REPORTS_DIR / f"{video_id}.json", "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"خطأ في التحليل: {e}")

    threading.Thread(target=background_task, daemon=True).start()
    return {"status": "started"}

@app.get("/api/progress/{video_id}")
async def get_progress(video_id: str):
    return {"progress": analysis_progress.get(video_id, 0)}

@app.get("/api/report/{video_id}")
async def get_report(video_id: str):
    path = REPORTS_DIR / f"{video_id}.json"
    if not path.exists():
        raise HTTPException(404, "التقرير لسه مش جاهز")
    with open(path, encoding="utf-8") as f:
        return json.load(f)

if __name__ == "__main__":
    print("\n" + "═" * 70)
    print("🎾 تنس فريدوم - النسخة الكاملة مع تحديث تقدم حقيقي")
    print("شغل السيرفر بالأمر:")
    print("   uvicorn main:app --reload --port 8000")
    print("افتح في المتصفح: http://localhost:8000")
    print("═" * 70)