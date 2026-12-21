"""Apply to an isolated reference tree only."""
from pathlib import Path
p=Path('web/src/reducers/editor.js')
s=p.read_text().replace('export default',"""const norm=items=>[...new Set(items.map(t=>t.trim().toLowerCase()).filter(Boolean))]
export default""").replace('action.payload.article.tagList : []','norm(action.payload.article.tagList) : []').replace('state.tagList.concat([state.tagInput])','norm([...state.tagList,state.tagInput])')
p.write_text(s)
p=Path('api/conduit/apps/articles/serializers.py')
s=p.read_text().replace('    def create(self, validated_data):',"""    def to_internal_value(self, data):
        if 'tagList' in data:
            values=data['tagList']
            if not isinstance(values,list) or not all(isinstance(x,str) for x in values):
                raise serializers.ValidationError({'tagList':['invalid']})
            data=dict(data,tagList=list(dict.fromkeys(x.strip().lower() for x in values if x.strip())))
        return super().to_internal_value(data)

    def create(self, validated_data):""",1)
p.write_text(s)
p=Path('api/conduit/apps/articles/relations.py')
p.write_text(p.read_text().replace('tag=data, slug=data.lower()', "slug=data, defaults={'tag':data}").replace('return value.tag','return value.tag.lower()'))
p=Path('api/conduit/apps/articles/views.py')
p.write_text(p.read_text().replace('tags__tag=tag','tags__tag__iexact=tag'))
