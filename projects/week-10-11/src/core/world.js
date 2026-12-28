// World referee (Luoyi compound) ported from code/world.py.
// The Worker proposes an action through a model; this module decides whether
// the world accepts it and records the outcome.

export const PLACES = {
  gate_carriage: {
    id: 'gate_carriage', name: '洛邑院门车马处', element_id: 'place:gate_carriage', status: 'inferred', coords: [0, 0, 10.5], connections: ['courtyard'],
    ambient: '夯土院门外停着鲁君所赐一乘漆木车与两匹褐马，竖子执辔看守，北望可见成周礼院中庭。',
  },
  courtyard: {
    id: 'courtyard', name: '成周礼院中庭', element_id: 'place:courtyard', status: 'invented', coords: [0, 0, 1.5], connections: ['gate_carriage', 'archive_hall', 'ancestral_yard', 'mingtang_wall'],
    ambient: '十字石径交会于中庭古柏之下：正北夯土高台为周守藏室，东登太祖后稷庙右阶，西接明堂四门墉画廊，南出院门。',
  },
  archive_hall: {
    id: 'archive_hall', name: '周守藏室（藏书堂）', element_id: 'place:archive_hall', status: 'evidenced', coords: [0, 0.6, -7.5], connections: ['courtyard'],
    ambient: '四阿重屋之下幽静微暗，木格简架层叠陈列周室礼典韦编竹简，黑漆低案前铺有两领蒲席。',
  },
  ancestral_yard: {
    id: 'ancestral_yard', name: '太祖后稷庙右阶前', element_id: 'place:ancestral_yard', status: 'evidenced', coords: [8.5, 0.4, 0.5], connections: ['courtyard'],
    ambient: '宗庙崇阶肃穆，右阶前立着一尊三缄其口的青铜金人，旁设双柱悬吊的宥坐欹器与盛水铜鉴。',
  },
  mingtang_wall: {
    id: 'mingtang_wall', name: '明堂四门墉画廊', element_id: 'place:mingtang_wall', status: 'evidenced', coords: [-8.5, 0.3, 0.5], connections: ['courtyard'],
    ambient: '长廊白灰墉壁上以朱墨绘有尧舜垂拱之容、桀纣倾覆之象，正中为周公抱幼主成王负斧扆南面朝诸侯之图。',
  },
};

export const OBJECTS = {
  lu_carriage: {
    id: 'lu_carriage', name: '鲁君所赐一乘车两马', element_id: 'object:lu_carriage', status: 'evidenced', place_id: 'gate_carriage',
    summary: '独辀双轮木车，驾二褐马，载自鲁适周之通关符节与束脩贽礼。',
    detail: '据《史记·孔子世家》，南宫敬叔言于鲁昭公，鲁君赐一乘车、两马、一竖子俱适周问礼。马匹方歇息龁草。',
  },
  courtyard_pine: {
    id: 'courtyard_pine', name: '中庭古柏与指路石础', element_id: 'object:courtyard_pine', status: 'invented', place_id: 'courtyard',
    summary: '庭中苍柏与方位石础，标示北守藏室、东后稷庙阶、西明堂廊、南院门。',
    detail: '石础刻方位：北入守藏室，东诣后稷庙阶，西观明堂墉画，南返车马院门。',
  },
  bamboo_slips: {
    id: 'bamboo_slips', name: '守藏室周礼竹简与木架', element_id: 'object:bamboo_slips', status: 'inferred', place_id: 'archive_hall',
    summary: '分层木架陈列韦编竹简，签牌题有宗庙迁主、丧葬日食变礼与史佚旧章。',
    detail: '简册墨迹古朴，其中数卷载：『天子崩、国君薨，祝取群庙之主藏诸祖庙，主出庙入庙必跸』『助葬及堩遇日食，止柩就道右，止哭以听变』『下殇用棺衣棺，自史佚始』。',
  },
  writing_desk: {
    id: 'writing_desk', name: '守藏史漆几案与坐席', element_id: 'object:writing_desk', status: 'inferred', place_id: 'archive_hall',
    summary: '黑漆朱纹低案，置削刀与散简，案前对铺两领蒲席。',
    detail: '案上一枚竹简墨迹未干，似为守藏史日常校理旧典所用；主宾两席相距数尺，合于先秦跽坐请益之度。',
  },
  golden_man: {
    id: 'golden_man', name: '三缄其口金人', element_id: 'object:golden_man', status: 'evidenced', place_id: 'ancestral_yard',
    summary: '庙堂右阶前的青铜立人，唇口封以三道横缄，背部刻满铭文。',
    detail: '金人背铭曰：『古之慎言人也，戒之哉！无多言，多言多败；无多事，多事多患。安乐必戒，无所行悔……诚能慎之，福之根也；口是何伤，祸之门也。强梁者不得其死，好胜者必遇其敌……执雌持下，人莫逾之；江海虽左，长于百川，以其卑也。天道无亲，而能下人。戒之哉！』',
  },
  yiqi_vessel: {
    id: 'yiqi_vessel', name: '宥坐欹器', element_id: 'object:yiqi_vessel', status: 'inferred', place_id: 'ancestral_yard',
    summary: '双柱横枢悬吊的青铜尖底戒器，旁有铜鉴与水勺，可挹水注之。',
    detail: '此即先王宥坐之器：虚则欹（空器斜倾），中则正（注水适中则端平），满则覆（注水盈满则翻转倾泻复归虚欹）。',
  },
  mingtang_murals: {
    id: 'mingtang_murals', name: '明堂四门墉画', element_id: 'object:mingtang_murals', status: 'evidenced', place_id: 'mingtang_wall',
    summary: '白灰壁面绘尧舜之容、桀纣之象，以及周公相成王抱之负斧扆朝诸侯之图。',
    detail: '墉壁左绘尧舜端拱安民之容，右绘桀纣骄纵危亡之象，各有善恶兴废之诫；正中绘周公辅佐幼主成王，背负斧纹屏风（斧扆）南面以朝诸侯，尽显周初制礼作乐之盛。',
  },
};

export const CHARACTERS_INIT = {
  confucius: {
    id: 'confucius', name: '孔丘（仲尼）', short_name: '孔子', role: 'agent', element_id: 'person:confucius', status: 'evidenced',
    place_id: 'gate_carriage', pose: 'idle', last_utterance: '', focus: null, bowed_to_laozi: false, inspected: [],
  },
  laozi: {
    id: 'laozi', name: '老聃（守藏室之史）', short_name: '老聃', role: 'agent', element_id: 'person:laozi', status: 'evidenced',
    place_id: 'archive_hall', pose: 'seated', last_utterance: '', focus: null, bowed_to_confucius: false, inspected: ['bamboo_slips'],
  },
  nangong: {
    id: 'nangong', name: '南宫敬叔（你 / 随行弟子）', short_name: '南宫敬叔', role: 'player', element_id: 'person:nangong', status: 'evidenced',
    place_id: 'gate_carriage', pose: 'idle', last_utterance: '', focus: null, inspected: [],
  },
  servant: {
    id: 'servant', name: '御车竖子', short_name: '竖子', role: 'scripted', element_id: 'person:servant', status: 'evidenced',
    place_id: 'gate_carriage', pose: 'guarding', last_utterance: '夫子与孟氏大夫放心入内考礼，小人在此看守鲁君所赐车马。', focus: null, inspected: ['lu_carriage'],
  },
};

export const ANACHRONISM_TERMS = [
  '道德经', '论语', '史记', '礼记', '孔子家语', '庄子', '荀子', '秦始皇', '汉朝', '大汉', '佛教', '道教',
  '儒家学派', '道家学派', '函谷关著书', '五千言已成', '曾子问',
];

const clone = (v) => JSON.parse(JSON.stringify(v));
const nowUtcTime = () => new Date().toISOString().slice(11, 19);

export class WorldSim {
  constructor() {
    this.reset();
  }

  reset() {
    this.turn = 0;
    this.yiqi_state = 'empty';
    this.yiqi_angle_deg = 26.0;
    this.characters = clone(CHARACTERS_INIT);
    this.events = [];
    this.agent_memories = { confucius: [], laozi: [] };
    this._recordEvent(
      'world', 'gate_carriage', 'init', true,
      '【序幕 · 鲁昭公二十四年（约前518年）秋 · 东周洛邑】南宫敬叔奉孟僖子遗命师事孔丘，请于鲁君，获赐一乘车、两马、一竖子，同抵周王城。此刻车马初停院门外，周守藏室之史老聃正在北堂守藏室校理典籍简策。',
      { yiqi_state: this.yiqi_state },
    );
    return this.snapshot();
  }

  _recordEvent(actorId, placeId, action, accepted, narrative, detail = {}) {
    const ev = {
      event_id: this.events.length + 1,
      turn: this.turn,
      timestamp_utc: nowUtcTime(),
      actor_id: actorId,
      actor_name: this.characters[actorId] ? this.characters[actorId].short_name : '世界裁判',
      place_id: placeId,
      place_name: PLACES[placeId] ? PLACES[placeId].name : placeId,
      action,
      accepted,
      narrative,
      detail: detail || {},
    };
    this.events.push(ev);
    return ev;
  }

  _remember(agentId, note) {
    if (!this.agent_memories[agentId]) this.agent_memories[agentId] = [];
    const mem = this.agent_memories[agentId];
    mem.push(`[第${this.turn}步] ${note}`);
    if (mem.length > 10) mem.splice(0, mem.length - 10);
  }

  yiqiLabel() {
    if (this.yiqi_state === 'half') return '中而正（水量适中，器身端平，倾角 0°）';
    if (this.yiqi_state === 'overturned') return '满而覆（方才盈满倾覆泻空，今复斜欹，倾角 +26°）';
    return '虚而欹（腹中空虚，器身斜倾，倾角 +26°）';
  }

  availableActionsFor(actorId) {
    const ch = this.characters[actorId];
    const pid = ch.place_id;
    const place = PLACES[pid];
    const coPresent = Object.entries(this.characters)
      .filter(([cid, c]) => c.place_id === pid && cid !== actorId)
      .map(([cid, c]) => ({ id: cid, name: c.name }));
    const hereObjects = Object.entries(OBJECTS)
      .filter(([, o]) => o.place_id === pid)
      .map(([oid, o]) => ({ id: oid, name: o.name }));
    const neighbors = place.connections.map((nid) => ({ id: nid, name: PLACES[nid].name }));
    return {
      move_to_targets: neighbors,
      inspect_targets: hereObjects,
      co_present_people: coPresent,
      can_pour_yiqi: hereObjects.some((o) => o.id === 'yiqi_vessel'),
      can_remain_silent: true,
    };
  }

  perceive(agentId) {
    const ch = this.characters[agentId];
    const pid = ch.place_id;
    const place = PLACES[pid];
    const visiblePeople = Object.entries(this.characters)
      .filter(([cid, other]) => cid !== agentId && other.place_id === pid)
      .map(([cid, other]) => ({ id: cid, name: other.name, pose: other.pose, recent_utterance: other.last_utterance }));
    const visibleObjects = Object.entries(OBJECTS)
      .filter(([, obj]) => obj.place_id === pid)
      .map(([oid, obj]) => {
        const entry = { id: oid, name: obj.name, summary: obj.summary, already_inspected_by_you: ch.inspected.includes(oid) };
        if (oid === 'yiqi_vessel') entry.current_physical_state = this.yiqiLabel();
        if (ch.inspected.includes(oid)) entry.inspected_detail = obj.detail;
        return entry;
      });
    const audible = [];
    for (const ev of this.events.slice(-10)) {
      const fromPlace = ev.detail?.from_place;
      const toPlace = ev.detail?.to_place;
      if ((ev.place_id === pid || fromPlace === pid || toPlace === pid) && ev.accepted) {
        audible.push({ turn: ev.turn, actor: ev.actor_name, action: ev.action, what_happened: ev.narrative });
      }
    }
    return {
      turn: this.turn,
      you: {
        id: ch.id, name: ch.name, current_place_id: pid, current_place_name: place.name, pose: ch.pose,
        current_focus_target: ch.focus, objects_you_have_inspected: [...ch.inspected],
      },
      surroundings: {
        ambient_description: place.ambient,
        adjacent_places_you_can_walk_to: place.connections.map((nid) => ({ id: nid, name: PLACES[nid].name })),
        people_here_with_you: visiblePeople,
        objects_visible_here: visibleObjects,
      },
      recent_audible_or_visible_events_here: audible.slice(-6),
      your_short_term_memory: (this.agent_memories[agentId] || []).slice(-6),
      available_actions: this.availableActionsFor(agentId),
    };
  }

  _reject(actorId, placeId, action, message, proposal) {
    if (actorId in this.agent_memories) this._remember(actorId, `动作未获世界允许：${message}`);
    return this._recordEvent(actorId, placeId, action, false, message, { rejected_proposal: proposal });
  }

  applyAction(actorId, proposal) {
    if (!(actorId in this.characters)) throw new Error(`Unknown actor_id: ${actorId}`);
    const ch = this.characters[actorId];
    const pid = ch.place_id;
    const actorLabel = ch.short_name;
    const action = String(proposal.action || '').trim().toLowerCase();
    const target = String(proposal.target || '').trim();
    const reason = String(proposal.reason || '').trim();

    if (['remain_silent', 'wait', 'observe'].includes(action)) {
      const thought = String(proposal.thought || '').trim();
      ch.pose = 'contemplating';
      ch.focus = null;
      const nar = actorId === 'nangong' && ['wait', 'observe'].includes(action)
        ? `${actorLabel}敛手静立于${PLACES[pid].name}，默观堂下动静。`
        : `${actorLabel}默然不语，敛容静思。`;
      const ev = this._recordEvent(actorId, pid, 'remain_silent', true, nar, { thought, reason });
      if (actorId in this.agent_memories) this._remember(actorId, `在${PLACES[pid].name}保持沉默（${thought || '静观其变'}）。`);
      return ev;
    }

    if (action === 'move_to') {
      const allowed = PLACES[pid].connections;
      if (!(target in PLACES)) {
        return this._reject(actorId, pid, action, `世界裁决拒绝：${actorLabel}欲前往未知地点“${target}”，该地点不存在。`, proposal);
      }
      if (target === pid) {
        return this._reject(actorId, pid, action, `世界裁决拒绝：${actorLabel}已在${PLACES[pid].name}，无需重复移动。`, proposal);
      }
      if (!allowed.includes(target)) {
        const allowedNames = allowed.map((n) => `${PLACES[n].name}(${n})`).join('、');
        return this._reject(actorId, pid, action, `世界裁决拒绝：${PLACES[pid].name}与${PLACES[target].name}不直接相邻（当前仅可步行至：${allowedNames}）。`, proposal);
      }
      const oldPid = pid;
      ch.place_id = target;
      ch.pose = 'walking';
      ch.focus = null;
      const nar = `${actorLabel}自${PLACES[oldPid].name}缓步移至${PLACES[target].name}。`;
      const ev = this._recordEvent(actorId, target, 'move_to', true, nar, { from_place: oldPid, to_place: target, reason });
      if (actorId in this.agent_memories) this._remember(actorId, `从${PLACES[oldPid].name}走到${PLACES[target].name}。`);
      return ev;
    }

    if (action === 'inspect') {
      if (!(target in OBJECTS)) return this._reject(actorId, pid, action, `世界裁决拒绝：不存在器物“${target}”。`, proposal);
      const obj = OBJECTS[target];
      if (obj.place_id !== pid) {
        return this._reject(actorId, pid, action, `世界裁决拒绝：“${obj.name}”位于${PLACES[obj.place_id].name}，不在${actorLabel}当前所在的${PLACES[pid].name}。`, proposal);
      }
      if (!ch.inspected.includes(target)) ch.inspected.push(target);
      ch.pose = 'inspecting';
      ch.focus = target;
      const extraState = target === 'yiqi_vessel' ? `（当前器态：${this.yiqiLabel()}）` : '';
      const nar = `${actorLabel}走近细观【${obj.name}】${extraState}：${obj.detail}`;
      const ev = this._recordEvent(actorId, pid, 'inspect', true, nar, { object_id: target, object_name: obj.name, reason });
      if (actorId in this.agent_memories) this._remember(actorId, `审视了${obj.name}，得知：${obj.detail.slice(0, 90)}…`);
      return ev;
    }

    if (action === 'pour_water') {
      if (pid !== 'ancestral_yard') {
        return this._reject(actorId, pid, action, `世界裁决拒绝：宥坐欹器设于太祖后稷庙右阶前，${actorLabel}身在${PLACES[pid].name}，无法注水。`, proposal);
      }
      const amount = String(proposal.amount || 'half').trim().toLowerCase();
      ch.pose = 'pouring';
      ch.focus = 'yiqi_vessel';
      const prevState = this.yiqi_state;
      let effect;
      if (['empty', 'drain', 'reset'].includes(amount)) {
        this.yiqi_state = 'empty';
        this.yiqi_angle_deg = 26.0;
        effect = '倾出余水，器腹复空，宥坐欹器向一侧斜欹（虚则欹，+26°）。';
      } else if (['half', 'moderate', 'medium'].includes(amount) && prevState !== 'half') {
        this.yiqi_state = 'half';
        this.yiqi_angle_deg = 0.0;
        effect = '以铜勺挹水徐注至半满，原本斜倾的欹器渐渐稳立端平（中则正，0°）！';
      } else {
        this.yiqi_state = 'overturned';
        this.yiqi_angle_deg = 26.0;
        effect = '继续注水至盈满器口，欹器重心骤失，轰然翻转倾覆，水尽泻于阶石，器身复归斜欹（满则覆，虚而欹）！';
      }
      if (!ch.inspected.includes('yiqi_vessel')) ch.inspected.push('yiqi_vessel');
      const nar = `${actorLabel}执勺向【宥坐欹器】注水——${effect}`;
      const ev = this._recordEvent(actorId, pid, 'pour_water', true, nar, {
        previous_state: prevState, requested_amount: amount, new_state: this.yiqi_state, angle_deg: this.yiqi_angle_deg, reason,
      });
      for (const [cid, c] of Object.entries(this.characters)) {
        if (c.place_id === pid && cid in this.agent_memories) this._remember(cid, `亲见${actorLabel}注水试宥坐欹器：${effect}`);
      }
      return ev;
    }

    if (action === 'bow') {
      if (!(target in this.characters) || target === actorId) {
        return this._reject(actorId, pid, action, `世界裁决拒绝：行揖礼对象“${target}”无效。`, proposal);
      }
      const other = this.characters[target];
      if (other.place_id !== pid) {
        return this._reject(actorId, pid, action, `世界裁决拒绝：${other.short_name}此刻在${PLACES[other.place_id].name}，不在${PLACES[pid].name}，无法当面行揖礼。`, proposal);
      }
      ch.pose = 'bowing';
      ch.focus = target;
      if (actorId === 'confucius' && target === 'laozi') ch.bowed_to_laozi = true;
      else if (actorId === 'laozi' && target === 'confucius') ch.bowed_to_confucius = true;
      const nar = `${actorLabel}整冠敛袖，向${other.short_name}恭敬拱手行揖礼。`;
      const ev = this._recordEvent(actorId, pid, 'bow', true, nar, { target_id: target, target_name: other.short_name, reason });
      if (actorId in this.agent_memories) this._remember(actorId, `在${PLACES[pid].name}向${other.short_name}行揖礼。`);
      return ev;
    }

    if (action === 'speak') {
      let utterance = String(proposal.utterance || '').trim().replace(/\s+/g, ' ');
      const tone = String(proposal.tone || '平实').trim();
      if (!utterance) return this._reject(actorId, pid, action, `世界裁决拒绝：${actorLabel}提议发言但内容为空。`, proposal);
      const badTerms = ANACHRONISM_TERMS.filter((t) => utterance.includes(t));
      if (badTerms.length) {
        return this._reject(actorId, pid, action, `世界史观防越界拦截：台词含公元前518年尚不存在的后世词汇（${badTerms.join('、')}），已退回。`, proposal);
      }
      const coIds = Object.entries(this.characters)
        .filter(([cid, c]) => c.place_id === pid && cid !== actorId)
        .map(([cid]) => cid);
      let listenerLabel;
      if (target && !['all', 'here', ''].includes(target) && target in this.characters) {
        if (this.characters[target].place_id !== pid) {
          const otherName = this.characters[target].short_name;
          return this._reject(actorId, pid, action, `世界裁决拒绝：${otherName}不在${PLACES[pid].name}（而在${PLACES[this.characters[target].place_id].name}），隔室不可闻。`, proposal);
        }
        listenerLabel = `对${this.characters[target].short_name}`;
      } else if (coIds.length) listenerLabel = '对在场众人';
      else listenerLabel = '独处自语';
      if (utterance.length > 140) utterance = utterance.slice(0, 139) + '…';
      ch.pose = 'speaking';
      ch.last_utterance = utterance;
      ch.focus = target && target in this.characters && target !== actorId ? target : null;
      const nar = `${actorLabel}${listenerLabel}言（${tone}）：「${utterance}」`;
      const ev = this._recordEvent(actorId, pid, 'speak', true, nar, {
        target: target || 'all', utterance, tone, listeners: coIds, reason,
      });
      if (actorId in this.agent_memories) this._remember(actorId, `我${listenerLabel}说：「${utterance}」`);
      if (actorId === 'nangong' && target === 'servant' && pid === 'gate_carriage') {
        const reply = '竖子拱手应道：「大夫放心，两马草料俱足，车轮轴辖已验，只候夫子与大夫考礼毕归鲁。」';
        this.characters.servant.last_utterance = '两马草料俱足，只候夫子与大夫考礼毕归鲁。';
        this._recordEvent('servant', pid, 'speak', true, reply, { target: 'nangong', scripted: true });
      }
      return ev;
    }

    return this._reject(actorId, pid, action || 'unknown', `世界裁决拒绝：未知动作类型“${action}”。`, proposal);
  }

  snapshot() {
    return {
      turn: this.turn,
      yiqi: { state: this.yiqi_state, angle_deg: this.yiqi_angle_deg, label: this.yiqiLabel() },
      places: Object.values(PLACES),
      objects: Object.entries(OBJECTS).map(([oid, obj]) => ({
        ...obj, dynamic_state: oid === 'yiqi_vessel' ? this.yiqiLabel() : null,
      })),
      characters: Object.values(this.characters),
      player_available_actions: this.availableActionsFor('nangong'),
      events: this.events.slice(-40),
    };
  }
}
