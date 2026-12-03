"""English for PM3.EXE strings that move (tools/build.py packs them into the old strings' bytes and repoints their
pointer words). Each run: (start, end, [(pointer word, Japanese address, Japanese, English)]). Descriptions are shown
two lines high in the Triangle help window (schedule grids, shop): build.py word-wraps them to DESC_PX.
"""

DESC_PX = 222  # the help window breaks an ASCII line itself past 222 px (226 broke)

# Activity names and help (table at 8009FA28, 16 bytes per activity: place, name, ..., help), and the reasons a
# schedule changed (8009FD04..1C)
ACTIVITIES = (0x80041F3C, 0x800424A4, [
    (0x8009FBBC, 0x80041F3C, '親子でなかよく観光へ。どうせわたしゃお留守番でしょ。',
     "A family sightseeing trip. I'll mind the house, I suppose."),
    (0x8009FBB8, 0x80041F74, 'バカンス', 'Vacation'),
    (0x8009FBAC, 0x80041F80, '診療所に入院して病気を治します。こっちはお金がかかるよ\x1bn。',
     'Stay at the clinic until she is well. This costs money.'),
    (0x8009FB9C, 0x80041FBC, '自宅で静養して病気を治します。お金はかかりません。',
     'Rest at home until she is well. It costs nothing.'),
    (0x8009FB98, 0x80041FF0, '自宅で休む', 'Rest'),
    (0x8009FB8C, 0x80041FFC, 'お嬢様の好きにさせます。ま、大丈夫でしょ。',
     "Let her do as she likes. She'll be fine... probably."),
    (0x8009FB88, 0x80042028, '自由行動', 'Free Time'),
    (0x8009FB7C, 0x80042034, '酒場でお客さんの相手をします。大丈夫かナ？',
     'Keep the customers company at the tavern. Is that wise?'),
    (0x8009FB78, 0x80042060, 'ホステス', 'Hostess'),
    (0x8009FB6C, 0x8004206C, '街の酒場でウエイトレスのお仕事。', 'Waiting tables at the town tavern.'),
    (0x8009FB5C, 0x80042090, '自宅で掃除や炊事をします。', 'Cleaning and cooking at home.'),
    (0x8009FB58, 0x800420AC, '家事手伝い', 'Housework'),
    (0x8009FB4C, 0x800420B8, '酒場で酔っぱらいや悪人を追い払う仕事です。危険かも？',
     'Throwing drunks and crooks out of the tavern. Risky?'),
    (0x8009FB3C, 0x800420F0, '王様の宮殿でメイドのお仕事。王子様に会えるかな？',
     "Maid work at the King's palace. Will she meet the Prince?"),
    (0x8009FB2C, 0x80042124, '託児所で小さな子供たちの世話をします。', 'Looking after little children at the nursery.'),
    (0x8009FB1C, 0x8004214C, '貴族のお屋敷で子供に勉強を教えます。', "Teaching a noble family's children at their manor."),
    (0x8009FB18, 0x80042174, '家庭教師', 'Tutor'),
    (0x8009FB0C, 0x80042180, '大工さんの見習いとして、建築現場で働きます。',
     "Working on a building site as a carpenter's apprentice."),
    (0x8009FAFC, 0x800421B0, '鉱山で男の坑夫たちに交じっての力仕事です。大変そう。',
     'Heavy work in the mine alongside the miners. Sounds tough.'),
    (0x8009FAEC, 0x800421E8, 'お金持ちの貴族の屋敷で、お掃除や炊事をします。', "Cleaning and cooking at a rich noble's manor."),
    (0x8009FADC, 0x80042218, '市場のお店で店番のアルバイト。', 'Minding a stall at the market.'),
    (0x8009FACC, 0x80042238, '農場で農作業。野菜を作ったり家畜の世話をしたり。',
     'Farm work: growing vegetables and tending the animals.'),
    (0x8009FABC, 0x8004226C, 'まあ、ダイエット教室って感じです。', "Well, think of it as a diet class."),
    (0x8009FAB8, 0x80042290, '断食道場', 'Fasting'),
    (0x8009FAAC, 0x8004229C, '教会で道徳心を身に付けましょう。', 'Learning morals at the church.'),
    (0x8009FA8C, 0x800422C0, '昔からの礼儀作法を学ぶのもレディのたしなみです。',
     'Old-fashioned manners are part of being a lady.'),
    (0x8009FA88, 0x800422F4, '行儀見習い', 'Etiquette'),
    (0x8009FA7C, 0x80042300, '絵を習って芸術的センスを磨きます。', 'Learning to paint, to refine her artistic taste.'),
    (0x8009FA78, 0x80042324, '絵画教室', 'Painting'),
    (0x8009FA6C, 0x80042330, '歌と楽器を習って感性を磨きましょう。', 'Learning to sing and play, to refine her senses.'),
    (0x8009FA68, 0x80042358, '音楽教室', 'Music'),
    (0x8009FA5C, 0x80042364, 'お料理を習って家庭的な女の子に。', 'Learning to cook, to make her a homely girl.'),
    (0x8009FA58, 0x80042388, '料理教室', 'Cooking'),
    (0x8009FA4C, 0x80042394, 'ダンスを習って素敵なレディに変身。', 'Learning to dance, to make her a fine lady.'),
    (0x8009FA48, 0x800423B8, 'ダンス教室', 'Dance'),
    (0x8009FA3C, 0x800423C4, '剣の修行を通じて、体と心を鍛えます。', 'Sword training for body and mind.'),
    (0x8009FA38, 0x800423EC, '武術道場', 'Martial Arts'),
    (0x8009FA2C, 0x800423F8, '学校に行って教養と協調性を身に付けます。',
     'School, for knowledge and getting along with others.'),
    # reasons, printed into REASON_FORMATS below
    (0x8009FD18, 0x80042424, 'お金がないために', 'no money'),
    (0x8009FD14, 0x80042438, '娘のお願いで', 'she asked'),
    (0x8009FD10, 0x80042448, '子猫を看病したために', 'she nursed the kitten'),
    (0x8009FD0C, 0x80042460, '病気がなおったために', 'she got better'),
    (0x8009FD08, 0x80042478, '病気になったために', 'she fell ill'),
    (0x8009FD04, 0x8004248C, '雇い主に断られたために', 'the employer said no'),
])
# 8009FD1C points at the employer reason too
EXTRA_POINTERS = {0x8009FD1C: 0x8004248C}

# in place (lui/addiu references): activity, reason[, new activity]
REASON_FORMATS = {
    0x800424D8: ('「%s」は%s何もせずぶらぶらしていました。', '%s: %s,\nso she idled about.'),
    0x80042504: ('「%s」は%s「%s」に変更されました。', '%s: %s,\nso %s instead.'),
}

# Item help (shop, wardrobe): tables at 8009FD44.. and 800A026C.., 0x2C bytes per item
ITEMS = (0x80042564, 0x80042988, [
    (0x800A052C, 0x80042564, '非行化少女に人気のイカス服', 'Cool clothes, a hit with delinquent girls.'),
    (0x800A0500, 0x80042580, '世界のどこかにあるという猫王国からの輸入品',
     'Imported from a faraway cat kingdom.'),
    (0x800A04D4, 0x800425AC, '冬向きの厚手の生地で作った服あったかいヨ', 'Thick cloth made for winter. Nice and warm!'),
    (0x800A04A8, 0x800425D8, '夏向きの薄い生地で作った服', 'Light cloth made for summer.'),
    (0x800A047C, 0x800425F4, '始めから持っている服\nどんな季節にも似合うよね',
     'The clothes she started with. They suit any season.'),
    (0x800A0450, 0x80042624, '北国の武神が使ったという三つ叉の剛剣',
     'The three-pronged blade of the war god of the north.'),
    (0x800A0424, 0x8004264C, '美貌の女神が愛用したというあやしい香水', 'A bewitching perfume loved by the goddess of beauty.'),
    (0x800A03F8, 0x80042674, '風に乗って妖精の耳に入った詩や音楽を花に集めて作った\x1bn菓子',
     'A sweet made of songs the wind carried to fairy ears.'),
    (0x800A03CC, 0x800426B0, '心優しい女神が愛用したというクシ', 'A comb cherished by the kind-hearted goddess.'),
    (0x800A03A0, 0x800426D4, '偉大なる『森の王』の魂が眠るという泉の水',
     "Spring water where the Forest King's soul sleeps."),
    (0x800A0374, 0x80042700, '太古の昔、人間に法と秩序を与えたという伝説の種『食用』',
     'The legendary seed of law and order. (Edible)'),
    (0x800A0348, 0x80042738, '古代の女王の墓に植えられた『栄光の木』になる豊潤な果実',
     "Fruit of the Tree of Glory on an ancient queen's grave."),
    (0x800A031C, 0x80042770, '人間に知恵を授けたという伝説の木の実', 'The legendary fruit that gave mankind wisdom.'),
    (0x800A02F0, 0x80042798, '妖精の女王が朝露に魔法をかけて作った栄養ドリンク',
     'A tonic the Faery Queen made from enchanted morning dew.'),
    (0x800A02C4, 0x800427CC, '伝説のウサギ妖精をモデルにデザインされたスーツ', 'A suit modelled on the legendary bunny fairy.'),
    (0x800A0298, 0x800427FC, '南の国の歌姫が着用したという魅惑のドレス', 'The alluring dress of a southern diva.'),
    (0x800A026C, 0x80042828, '魔界のファッションデザイナーが作ったという不思議な\x1bnスーツ',
     'A strange suit by an underworld designer.'),
    (0x8009FE78, 0x80042864, 'お金はなくても心は錦\nハイ、にーっこり', 'No money, but a heart of gold. Big smile!'),
    (0x8009FE4C, 0x8004288C, 'おしゃれなよそ行きの服', 'Stylish clothes for going out.'),
    (0x8009FE20, 0x800428A4, '素敵なドレスに身をつつんで、華麗なレディに変身',
     'Dressed in this, she becomes a graceful lady.'),
    (0x8009FDF4, 0x800428D4, 'スポーティでボーイッシュなデザインの服', 'Sporty, boyish clothes.'),
    (0x8009FDC8, 0x800428FC, 'ほっぺが落ちそうな、おいしいごちそうです', 'A feast so good it melts in your mouth.'),
    (0x8009FD9C, 0x80042928, '美しい季節の花を集めました', 'A bunch of lovely seasonal flowers.'),
    (0x8009FD70, 0x80042944, 'ロマンチックなポエムを集めた本です', 'A book of romantic poems.'),
    (0x8009FD44, 0x80042968, 'かわいいクマのぬいぐるみです', 'A cute teddy bear.'),
])

# Activity places (the same table): the job and lesson pictures' words
PLACES = (0x800A88E4, 0x800A8944, [
    (0x8009FBA8, 0x800A88E4, '入院', 'Hospital'),
    (0x8009FB68, 0x800A88EC, '酒場', 'Tavern'),
    (0x8009FB48, 0x800A88F4, '用心棒', 'Bodyguard'),
    (0x8009FB38, 0x800A88FC, '王宮', 'Palace'),
    (0x8009FB28, 0x800A8904, '子守り', 'Babysitter'),
    (0x8009FB08, 0x800A890C, '大工', 'Carpenter'),
    (0x8009FAF8, 0x800A8914, '鉱山', 'Mine'),
    (0x8009FAE8, 0x800A891C, 'メイド', 'Maid'),
    (0x8009FAD8, 0x800A8924, '市場', 'Market'),
    (0x8009FAC8, 0x800A892C, '農場', 'Farm'),
    (0x8009FAA8, 0x800A8934, '教会', 'Church'),
    (0x8009FA28, 0x800A893C, '学校', 'Studies'),
])
