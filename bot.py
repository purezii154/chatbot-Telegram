import telegram
from telegram.ext import Application, CommandHandler, MessageHandler, filters
import googlemaps
import logging

# กำหนด API Keys
# (ข้อควรระวัง: ไม่ควรทำในโปรเจกต์จริงที่ต้องเผยแพร่)
TELEGRAM_BOT_TOKEN = "8487171863:AAF04C_ENC-zi3xqgzzQiexeSMGrkXWctQY"
GOOGLE_MAPS_API_KEY = "AIzaSyCSVSwGLhV8a_MPloF5CWSb6mlGKa33uBc"

# ตั้งค่า logging เพื่อให้แสดงข้อมูลการทำงาน
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)

# สร้าง client สำหรับ Google Maps API
gmaps = googlemaps.Client(key=GOOGLE_MAPS_API_KEY)


# ฟังก์ชันสำหรับคำสั่ง /start
async def start(update, context):
    """ส่งข้อความทักทายเมื่อผู้ใช้พิมพ์ /start"""
    await update.message.reply_text('สวัสดีครับ! ผมคือบอทแนะนำสถานที่ท่องเที่ยว คุณต้องการให้ผมแนะนำอะไรดีครับ? เช่น "แนะนำสถานที่ท่องเที่ยวในเชียงใหม่" หรือ "แนะนำร้านกาแฟที่กรุงเทพ"')

# ฟังก์ชันสำหรับค้นหาสถานที่
async def recommend_places(update, context):
    """รับคำสั่งจากผู้ใช้ และส่งคำแนะนำสถานที่กลับไป"""
    user_query = update.message.text
    await update.message.reply_text("กำลังค้นหาสถานที่จ้า... รอแป๊บ!!")

    try:
        # ใช้การแยกคำสั่งแบบง่ายๆ โดยใช้ "ใน"
        if "ใน" in user_query:
            # แยกคำค้นหาและเมือง เช่น "ร้านกาแฟ" และ "เชียงใหม่"
            search_query, city = user_query.split("ใน")
        else:
            search_query = user_query
            city = "ไทย" # ถ้าไม่มีระบุเมือง จะค้นหาในประเทศไทยเป็นค่าเริ่มต้น
        
        search_query = search_query.strip()
        city = city.strip()
        
        logging.info(f"Parsed search query: '{search_query}', City: '{city}'")

        # ค้นหาสถานที่โดยใช้ Google Maps Places API
        places = gmaps.places(f"{search_query} ใน {city}", language='th')
        
        if not places['results']:
            await update.message.reply_text("ขออภัยครับ ไม่พบสถานที่ที่คุณต้องการ")
            return

        # เลือกมา 3 สถานที่แรก
        selected_places = places['results'][:10]
        
        for place in selected_places:
            place_id = place['place_id']
            place_details = gmaps.place(
                place_id=place_id,
                fields=['name', 'rating', 'user_ratings_total', 'formatted_address', 'opening_hours', 'photo', 'url']
            )['result']
            
            # ดึงข้อมูลที่จำเป็น
            name = place_details.get('name', 'ไม่ระบุ')
            rating = place_details.get('rating', 'ยังไม่มีคะแนน')
            user_ratings_total = place_details.get('user_ratings_total', 0)
            address = place_details.get('formatted_address', 'ไม่ระบุที่อยู่')
            
            # จัดการเวลาเปิด-ปิด
            opening_hours = 'ไม่ระบุเวลาทำการ'
            if place_details.get('opening_hours') and place_details['opening_hours'].get('weekday_text'):
                opening_hours_list = place_details['opening_hours']['weekday_text']
                opening_hours = "\n".join(opening_hours_list)
            
            # สร้าง URL ของรูปภาพจาก Place Photo API
            photo_url = ''
            if 'photos' in place_details and len(place_details['photos']) > 0:
                photo_reference = place_details['photos'][0]['photo_reference']
                photo_url = f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=400&photoreference={photo_reference}&key={GOOGLE_MAPS_API_KEY}"
            
            # สร้าง URL ของแผนที่
            map_url = place_details.get('url', f"https://www.google.com/maps/place/?q=place_id:{place_id}")
            
            # สร้างข้อความสำหรับตอบกลับ
            message = f"""
✨ **{name}** ✨
⭐ **คะแนนรีวิว**: {rating} ({user_ratings_total} รีวิว)
⏰ **เวลาทำการ**:
{opening_hours}
📍 **ที่อยู่**: {address}
🔗 **Google Map**: [คลิกที่นี่แหละ]({map_url})
            """
            
            # ส่งรูปภาพและข้อความ
            if photo_url:
                await update.message.reply_photo(photo=photo_url, caption=message, parse_mode='Markdown')
            else:
                await update.message.reply_text(message, parse_mode='Markdown')

    except Exception as e:
        logging.error(f"Error occurred: {e}")
        await update.message.reply_text("เกิดข้อผิดพลาดในการค้นหา กรุณาลองใหม่อีกครั้ง")

def main():
    """ฟังก์ชันหลักสำหรับรันบอท"""
    # สร้าง Application เพื่อรันบอท
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # เพิ่ม handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, recommend_places))

    # เริ่มการทำงานของบอท
    logging.info("น้องบอทตัวน้อยๆ กำลังทำงาน...")
    application.run_polling()

if __name__ == '__main__':
    main()