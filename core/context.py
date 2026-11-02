"""
ULTRON CORE ENGINE v1.0 — Shared Context & Pipeline Data Structure
Holds state as the prompt travels through all 14 layers.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional

@dataclass
class UltronContext:
    # 1. Input Capture
    raw_input: str
    input_type: str = "text"  # text, voice, file, image
    # Komutun geldiği kanal: "desktop" veya Telegram chat_id. Dosya arama
    # sonuçları kanal başına tutulur — telefondaki "2'yi gönder", masaüstünde
    # yapılan aramanın 2. dosyasını göndermesin.
    kanal: str = "desktop"
    
    # 2. Input Normalization
    normalized_input: str = ""
    
    # 3. Intent Analyzer
    intent: str = "UNKNOWN"
    confidence: float = 0.0
    intent_source: str = "regex"  # "regex" | "llm" — gözlemlenebilirlik için

    # Context Manager (Faz 2) — eksik referanslar bağlamdan dolduruldu mu?
    # Örn: ["'onu' → staj raporu.pdf"]. Kullanıcıya gösterilir; sessiz tahmin
    # yapılmaz, yanlış dosyayı fark etmeden göndermesin.
    baglam_notlari: List[str] = field(default_factory=list)

    # 4. Entity Extraction
    entities: Dict[str, Any] = field(default_factory=dict)
    # LLM niyet çözücünün çıkardığı kanonik parametreler (EntityExtraction bunları
    # ezmez; execution katmanı tercih eder). Örn: {"song_title": "motivasyon"}
    llm_entities: Dict[str, Any] = field(default_factory=dict)
    
    # 5. Memory Context
    user_memories: List[str] = field(default_factory=list)
    recent_context: List[Dict[str, str]] = field(default_factory=list)
    # Öğrenme katmanı (features/chat_learning.py):
    #   ogrenme_blogu   → geçmiş konuşma arşivinden geri çağrılanlar (prompt'a girer)
    #   ogrenme_profili → gözlenmiş alışkanlıklar ("sabahları brifing ister")
    # İkisi de yalnızca LLM'in cevaplayacağı niyetlerde doldurulur; deterministik
    # komutlar arşive sorgu atıp boşuna yavaşlamaz.
    ogrenme_blogu: str = ""
    ogrenme_profili: List[str] = field(default_factory=list)
    # Öğrenilmiş bir kalıp niyeti belirlediyse kullanıcıya BİLDİRİLİR.
    # Sessiz öğrenme = bir gün sessizce yanlış komut çalışması.
    ogrenme_notu: str = ""
    # O turda ölçülen duygu — yalnızca gerçek sohbette dolar (komut cümlesinin
    # duygusu yoktur). Arşive turun yanına yazılır: "ne zaman / neyden
    # bahsederken" sorusu ancak saat ve metinle AYNI satırda cevaplanabilir.
    ruh_hali: str = ""
    
    # 6. Security Analyzer
    security_score: int = 0  # 0-100+
    security_level: str = "SAFE"  # SAFE (0-20), INFO (20-60), CONFIRM (60-80), DOUBLE_CONFIRM (80-100), FORBIDDEN (100+)
    security_message: str = ""
    # Onay kartı onaylanınca ÇALIŞTIRILACAK komut. Boşsa kullanıcının ham
    # cümlesi çalışır (eski davranış). Ajan (core/ajan.py) riskli bir araçta
    # durduğunda buraya o aracın kanonik komut cümlesini yazar — kullanıcının
    # uzun serbest cümlesi confirmed_executor'ın regex'lerine uymayabilir.
    onay_komutu: Optional[str] = None
    # Ajanın bu turda çağırdığı araçlar: [{"arac", "metin", "durum"}] — izleme
    # ve öğrenme kaydı için.
    ajan_izi: List[Dict[str, Any]] = field(default_factory=list)

    # 7. Task Planner
    subtasks: List[str] = field(default_factory=list)
    
    # 8. Tool Selection Engine
    selected_tools: List[str] = field(default_factory=list)
    
    # 9. Prompt Generator
    enriched_prompt: str = ""
    # Gerçek çok turlu sohbet (features/sohbet.py): Ollama /api/chat mesajları.
    # Ollama dışındaki sağlayıcılar enriched_prompt'u kullanmaya devam eder.
    sohbet_mesajlari: List[Dict[str, str]] = field(default_factory=list)
    # Sohbet cevabındaki "[ÖNERİ: komut]" etiketi (features/inisiyatif.py):
    # kullanıcı "olur" derse çalışacak komut. Kendiliğinden YÜRÜTÜLMEZ.
    sohbet_onerisi: Optional[str] = None
    
    # 10. LLM Core
    llm_response: str = ""
    # LLM gerçekten engine içinde çağrıldı mı? (False ise llm_response ham prompt'tur
    # ve çağıran UI streaming için kendi LLM worker'ını çalıştırmalıdır.)
    llm_generated: bool = False
    
    # 11. Action Planner
    action_plan: List[Dict[str, Any]] = field(default_factory=list)
    
    # 12. Execution Engine
    execution_success: bool = False
    execution_result: Optional[str] = None
    # Hangi araç hangi argümanlarla çalıştı — Recovery Engine (Faz 4) bunlarla
    # alternatif üretir. `son_arac_sonucu` ham AracSonuc'tur (bellekte kalır).
    son_arac: Optional[str] = None
    son_arac_argumanlari: Dict[str, Any] = field(default_factory=dict)
    son_arac_sonucu: Any = None
    
    # 13. Result Checker
    verification_passed: bool = True
    error_reason: Optional[str] = None
    
    # 14. Response Builder
    final_output: str = ""
    ui_state: str = "idle"
